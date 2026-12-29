"""Append-only record of a run, written while the run is still going.

`manifest.py` writes the outcome of every conversation, but only once the whole
sweep has returned. A run over 910 conversations takes ~15 hours, so "once it
returns" is a promise the process may not live to keep: a crash at hour 12
leaves the exported files on disk with nothing saying which conversation each
one is, which failed, or how many were never attempted.

This module is the record that survives that. One line per conversation, written
as it happens.

**NDJSON rather than rewriting the manifest.** Rewriting the whole manifest after
each conversation costs 414.505 entry-writes over a run
(`python3 -c "print(sum(range(1, 911)))"`), and — the part that actually matters
— `Path.write_text` truncates before it writes, so a crash during rewrite 700
empties the one file holding the record. An append cannot destroy what is
already on disk, and a crash mid-line leaves a partial final line that
:func:`read_journal` discards while keeping the 699 before it.

**`fsync` on every append.** Without it a `kill -9` still keeps the data — the
bytes are in the operating system's buffer — but a power cut or a kernel panic
does not. At ~60 seconds per conversation, 910 `fsync` calls are free.

The journal carries no conversation titles. `ADR-0001` keeps real names out of
`data/` by default, and the `chat_id` → title index stays the separate,
flag-gated file `manifest.write_chat_index` already writes.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any, TextIO, TypedDict

from whatsapp_chat_extractor.writers import (
    DEFAULT_DATA_DIR,
    ensure_private_dir,
    private_opener,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from whatsapp_chat_extractor.manifest import ChatOutcome

logger = logging.getLogger(__name__)

JOURNAL_SCHEMA_VERSION = 1

# Every line carries this key, so a reader never has to infer a record's kind
# from which fields happen to be present.
RECORD_HEADER = "header"
RECORD_OUTCOME = "outcome"


class JournalHeader(TypedDict):
    """What the run knew about itself before it opened the first conversation."""

    record: str
    schema_version: int
    run_id: str
    started_at: str
    chats_enumerated: int
    enumeration: str
    sweeps: int
    duplicate_chat_ids: list[str]
    renamed: bool
    enumerated_chat_ids: list[str]


def journal_path(run_id: str, data_dir: Path | None = None) -> Path:
    """Where the journal for one run lives.

    Args:
        run_id: Identity minted once at the start of the run.
        data_dir: Destination root (default ``data/``).

    Returns:
        Path: The journal file, which may not exist yet.
    """
    root = data_dir or DEFAULT_DATA_DIR
    return root / f"run_journal_{run_id}.ndjson"


def mend_torn_tail(path: Path) -> None:
    """Make an interrupted NDJSON file safe to append to.

    A crash mid-write leaves a last line that is not a record, usually with no
    newline, and the next append would leave it in the *middle* of the file,
    which :func:`read_journal` rightly refuses. That line is cut, whether or not
    a newline follows it, because no reader can use it; a last line that is whole
    and only lost its newline gets the newline back.

    Args:
        path: File about to be opened for appending. May not exist.

    Raises:
        OSError: If the file cannot be read or shortened.
    """
    if not path.is_file():
        return
    content = path.read_bytes()
    # `read_journal` skips blank lines, so the last record is above them.
    written = content.rstrip()
    keep = written.rfind(b"\n") + 1
    whole = _decode_line(written[keep:]) is not None
    if not written or (whole and content.endswith(b"\n")):
        return
    with path.open("r+b") as handle:
        if whole:
            handle.seek(0, os.SEEK_END)
            handle.write(b"\n")
        else:
            handle.truncate(keep)
        handle.flush()
        os.fsync(handle.fileno())
    logger.warning(
        "%s: the last write was interrupted; %s", path,
        "restored its line ending" if whole
        else f"dropped {len(content) - keep} byte(s) of an incomplete record",
    )


def open_journal(run_id: str, data_dir: Path | None = None) -> TextIO:
    """Open the run's journal for appending, creating the directory if needed.

    Opened in append mode rather than write mode so that resuming a run against
    an existing journal extends the record instead of erasing it.

    Args:
        run_id: Identity minted once at the start of the run.
        data_dir: Destination root (default ``data/``).

    Returns:
        TextIO: Handle the caller must close.

    Raises:
        OSError: If the directory or file cannot be opened.
    """
    root = data_dir or DEFAULT_DATA_DIR
    ensure_private_dir(root)
    path = journal_path(run_id, data_dir)
    mend_torn_tail(path)
    logger.info("Journal at %s", path)
    return open(path, "a", encoding="utf-8", opener=private_opener)


def _append_record(handle: TextIO, payload: dict[str, Any]) -> None:
    """Write one JSON record as a line and force it to disk.

    Args:
        handle: Journal handle from :func:`open_journal`.
        payload: The record. Serialized on a single line — a newline inside it
            would split one record into two unparseable ones.

    Raises:
        OSError: If the write or the sync fails.
    """
    handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    handle.flush()
    os.fsync(handle.fileno())


def write_header(
    handle: TextIO,
    *,
    run_id: str,
    started_at: str,
    chats_enumerated: int,
    enumeration: str,
    sweeps: int,
    duplicate_chat_ids: Iterable[str] = (),
    renamed: bool = False,
    enumerated_chat_ids: Iterable[str] = (),
) -> None:
    """Record what the enumeration found, before the first conversation opens.

    Written at that exact point on purpose: `chats_enumerated` is what makes a
    reconstructed manifest able to say how many conversations were never
    attempted, and a header written at the end would never exist for the runs
    this module is for.

    Args:
        handle: Journal handle from :func:`open_journal`.
        run_id: Identity minted once at the start of the run.
        started_at: When the run began, from ``manifest.now``.
        chats_enumerated: How many conversations the sweep found.
        enumeration: `ADR-0005`'s verdict — `converged`, `unconverged` or
            `truncated`.
        sweeps: How many full sweeps ran.
        duplicate_chat_ids: Digests that two conversations were seen to share.
        renamed: Whether the operator states that every title an earlier pass
            saw shared has been made unique since.
        enumerated_chat_ids: Every digest the sweep found, in list order, so
            that a journal read without a browser can say which conversations
            were never reached and not only how many.

    Raises:
        OSError: If the write or the sync fails.
    """
    header: JournalHeader = {
        "record": RECORD_HEADER,
        "schema_version": JOURNAL_SCHEMA_VERSION,
        "run_id": run_id,
        "started_at": started_at,
        "chats_enumerated": chats_enumerated,
        "enumeration": enumeration,
        "sweeps": sweeps,
        "duplicate_chat_ids": list(duplicate_chat_ids),
        "renamed": renamed,
        "enumerated_chat_ids": list(enumerated_chat_ids),
    }
    _append_record(handle, dict(header))


def append_outcome(handle: TextIO, outcome: ChatOutcome) -> None:
    """Record the outcome of one conversation, durably, before the next opens.

    Args:
        handle: Journal handle from :func:`open_journal`.
        outcome: Entry from ``manifest.exported``, ``failed`` or ``skipped``.

    Raises:
        OSError: If the write or the sync fails.
    """
    payload: dict[str, Any] = {"record": RECORD_OUTCOME, **outcome}
    _append_record(handle, payload)


def _decode_line(chunk: bytes) -> dict[str, Any] | None:
    """One journal line as a record, or None when it is not one.

    Decoding is per line rather than over the whole file because a crash can cut
    a line mid-character: `bytes.decode` over the file would raise and lose
    every valid line before the break.

    Args:
        chunk: The raw line, without its newline.

    Returns:
        dict[str, Any] | None: The record, or None if the bytes are not valid
            UTF-8, not valid JSON, or not a JSON object.
    """
    try:
        text = chunk.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not text.strip():
        return None
    try:
        record = json.loads(text)
    except json.JSONDecodeError:
        return None
    return record if isinstance(record, dict) else None


def read_journal(path: Path) -> tuple[JournalHeader | None, list[ChatOutcome]]:
    """Replay a journal, tolerating a crash in its final line and nothing else.

    A partial last line is the expected shape of an interrupted run, so it is
    dropped with a warning. A broken line anywhere *else* is corruption of a
    different kind — it means a record was damaged after it was written — and
    raises rather than silently shortening the record of the run.

    Args:
        path: Journal file, from :func:`journal_path`.

    Returns:
        tuple: The header (None when the file is absent or empty; merged by
            :func:`_merge_headers` when the run was resumed) and the outcomes in
            the order they were written, less the ones a later pass made
            meaningless (:func:`_drop_former_namesakes`, and every skip).

    Raises:
        ValueError: If a line other than the last one cannot be read as a
            record.
        OSError: If the file cannot be read.
    """
    if not path.is_file():
        return None, []
    chunks = [chunk for chunk in path.read_bytes().split(b"\n") if chunk.strip()]
    header: JournalHeader | None = None
    outcomes: list[ChatOutcome] = []
    for number, chunk in enumerate(chunks, start=1):
        record = _decode_line(chunk)
        if record is None:
            _reject_or_warn(path, number, len(chunks))
            break
        if record.get("record") == RECORD_HEADER:
            outcomes = _drop_former_namesakes(outcomes, header, record)  # type: ignore[arg-type]
            # A skip only says that one pass did not get to a conversation, and
            # a new pass is about to say it for itself.
            outcomes = [o for o in outcomes if o["outcome"] != "skipped"]
            header = _merge_headers(header, record)  # type: ignore[arg-type]
            continue
        outcomes.append(_as_outcome(record))
    return header, outcomes


def _drop_former_namesakes(
    outcomes: list[ChatOutcome], previous: JournalHeader | None, latest: JournalHeader
) -> list[ChatOutcome]:
    """Forget what was recorded for a title the operator has made unique.

    While two conversations share a title they share a digest, and its outcome
    may belong to either. Once the operator renames one, the digest names a
    single conversation again, and the earlier outcome could be the other one's:
    keeping it would skip a conversation that was never exported. While the
    title is still shared the outcome is kept, because one namesake is better
    than none and the run is reported incomplete anyway.

    Only the operator's word says a title was made unique. A pass that did not
    see the two side by side proves nothing: they drift apart in the list.

    Args:
        outcomes: Outcomes recorded before ``latest``.
        previous: The header merged so far, or None at the first one.
        latest: The header of the pass that is starting.

    Returns:
        list[ChatOutcome]: ``outcomes`` without the ambiguous ones.
    """
    if previous is None or not latest.get("renamed"):
        return outcomes
    resolved = _shared_ids(previous) - _shared_ids(latest)
    return [outcome for outcome in outcomes if outcome["chat_id"] not in resolved]


def _shared_ids(header: JournalHeader | None) -> set[str]:
    """Digests two conversations share, as far as ``header`` knows.

    Args:
        header: A journal header. One written before Sprint 013 has no such key.

    Returns:
        set[str]: The digests, empty when there are none.
    """
    return set() if header is None else set(header.get("duplicate_chat_ids", ()))


def _merge_headers(
    first: JournalHeader | None, latest: JournalHeader
) -> JournalHeader:
    """What a run knows about itself once a resume has enumerated again.

    The run started when its first pass did (`T-8`). The chat list is what the
    latest pass saw: keeping the first enumeration would leave a run whose first
    sweep did not converge reported as incomplete however often it was resumed.

    Args:
        first: The header merged so far, or None at the first one.
        latest: The header just read.

    Returns:
        JournalHeader: ``latest`` with the ``started_at`` of ``first``, and the
            titles ``first`` knew to be shared unless ``latest`` says they were
            renamed.
    """
    if first is None:
        return latest
    shared = _shared_ids(latest)
    if not latest.get("renamed"):
        shared |= _shared_ids(first)
    return {
        **latest, "started_at": first["started_at"],
        "duplicate_chat_ids": sorted(shared),
    }


def _reject_or_warn(path: Path, number: int, total: int) -> None:
    """Warn on a torn final line; raise on a broken one anywhere else.

    Args:
        path: The journal being read, named in both messages.
        number: 1-based line number that failed to decode.
        total: How many non-blank lines the file holds.

    Raises:
        ValueError: When the failing line is not the last one.
    """
    if number != total:
        raise ValueError(
            f"{path}: line {number} of {total} is not a readable record. Only a "
            "torn final line is tolerated; a broken line before the end means "
            "the journal was damaged after it was written."
        )
    logger.warning(
        "%s: discarding torn final line %s — the run was interrupted mid-write. "
        "The %s record(s) before it are intact.", path, number, number - 1,
    )


def _as_outcome(record: dict[str, Any]) -> ChatOutcome:
    """Strip the record discriminator, leaving the outcome as the manifest wants it.

    Args:
        record: A decoded outcome line.

    Returns:
        ChatOutcome: The same entry ``manifest.exported`` and friends produced.
    """
    outcome = {key: value for key, value in record.items() if key != "record"}
    return outcome  # type: ignore[return-value]


def _supersedes(outcome: ChatOutcome, standing: ChatOutcome) -> bool:
    """Whether a later outcome for a conversation replaces the standing one.

    Args:
        outcome: The later outcome.
        standing: The one that stands so far.

    Returns:
        bool: Always True over a conversation with no export. An export is
            replaced only by another export that holds no fewer messages: a
            retry that read less did not read the whole conversation, whatever
            it believes. A `truncated` one never replaces one that was not.
    """
    if standing["outcome"] != "exported":
        return True
    if outcome["outcome"] != "exported":
        return False
    if (
        outcome["completeness"] == "truncated"
        and standing["completeness"] != "truncated"
    ):
        return False
    return outcome["message_count"] >= standing["message_count"]


def standing_outcomes(outcomes: list[ChatOutcome]) -> list[ChatOutcome]:
    """The outcome that stands for each conversation, in first-seen order.

    A journal is append-only and a resumed run appends to the journal of the
    run it resumes, so one conversation can hold a `failed` line from the first
    attempt and an `exported` line from the retry. Both are true of the run's
    history; only one is true of its result, and counting both would report one
    conversation as failed and exported at the same time.

    It is the last one, unless a retry did worse than an export whose file is
    still on disk (:func:`_supersedes`).

    Args:
        outcomes: Every outcome the journal holds, in write order.

    Returns:
        list[ChatOutcome]: One entry per `chat_id`.
    """
    latest: dict[str, ChatOutcome] = {}
    for outcome in outcomes:
        standing = latest.get(outcome["chat_id"])
        if standing is None or _supersedes(outcome, standing):
            latest[outcome["chat_id"]] = outcome
    return list(latest.values())


def exported_chat_ids(path: Path) -> set[str]:
    """Which conversations a previous run finished, so a resume can skip them.

    Judged on the outcome that stands (:func:`standing_outcomes`). Only an
    `exported` conversation that was not `truncated` counts. A `failed` one is
    retried because nothing was written for it, a `skipped` one was never
    attempted at all, a `truncated` one is known to be cut short, and one whose
    title is shared may be another conversation's by now.

    Args:
        path: Journal file, from :func:`journal_path`.

    Returns:
        set[str]: Pseudonymous ids that need no new attempt. Empty when the journal is
            absent, which makes a resume against a missing journal a full run
            rather than an error.

    Raises:
        ValueError: If the journal is damaged before its final line.
    """
    header, outcomes = read_journal(path)
    shared = _shared_ids(header)
    return {
        outcome["chat_id"]
        for outcome in standing_outcomes(outcomes)
        if outcome["outcome"] == "exported"
        and outcome["completeness"] != "truncated"
        and outcome["chat_id"] not in shared
    }
