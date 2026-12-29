"""Join the per-conversation ``data/chat_*.json`` files into one NDJSON corpus.

The export run leaves one file per conversation (`writers.write_chat_export`).
A consumer of the corpus — the `ADR-0001 §2` "external AI / learning systems
read the JSON" case — otherwise has to open every one of them and union the set
by hand. This module produces the single artefact instead: a provenance header
line followed by one line per conversation, each carrying the schema v6 export
verbatim.

Consolidation is a union, never a transform (`ADR-0007` D3): no field is
flattened, dropped or recomputed, and the pseudonymous `chat_id` is passed
through untouched (`ADR-0001`). Which files belong to the corpus
is decided by the run manifest (`ADR-0008`): repeated runs leave several files
for one conversation, and the manifest names the one its run kept. Without a
manifest every file is read, and a `chat_id` that appears in two of them aborts
with a named error rather than being silently de-duplicated (`§D5`). An input that is not schema v6 aborts the
same way (`§D6`).

The module imports no browser: reading JSON files and writing one is work a
machine without Chromium must still be able to do (`§D4`).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from whatsapp_chat_extractor.writers import (
    SCHEMA_VERSION,
    ensure_private_dir,
    write_private_text,
)

logger = logging.getLogger(__name__)

CORPUS_SCHEMA_VERSION = 1

# Glob for the per-conversation export files this module consolidates.
CHAT_FILE_GLOB = "chat_*.json"
# Glob for the run manifests `resolve_source_run` reads a run id from.
MANIFEST_FILE_GLOB = "run_manifest_*.json"
MANIFEST_FILE_PREFIX = "run_manifest_"
# Returned by `resolve_source_run` when no manifest identifies the run.
UNKNOWN_SOURCE_RUN = "unknown"

# Discriminator on the corpus header line, matching `journal.RECORD_HEADER`.
RECORD_HEADER = "header"


def _utc_now_iso() -> str:
    """The current UTC instant as an ISO 8601 string with a ``Z`` suffix.

    Returns:
        str: A stamp such as ``2026-09-10T12:00:00Z``, in the exact format the
        export payload and the run manifest already use.
    """
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_chat_file(path: Path) -> dict:
    """Load one ``chat_*.json`` file and reject it when it is not schema v6.

    Args:
        path: The export file to read.

    Returns:
        dict: The parsed export, with every field the file carried.

    Raises:
        ValueError: If the file's ``schema_version`` is not
            ``writers.SCHEMA_VERSION``, or if the file has no ``chat_id``.
        OSError: If the file cannot be read.
    """
    with path.open(encoding="utf-8") as handle:
        chat = json.load(handle)
    schema = chat.get("schema_version")
    if schema != SCHEMA_VERSION:
        raise ValueError(
            f"{path.name} is schema {schema}, expected {SCHEMA_VERSION}"
        )
    if "chat_id" not in chat:
        raise ValueError(f"{path.name} has no chat_id")
    return chat


def _register_chat_id(chat_id: str, filename: str, seen: dict[str, str]) -> None:
    """Record ``chat_id`` as seen, aborting when another file already carried it.

    Args:
        chat_id: The pseudonymous identifier read from the current file.
        filename: The current file's name, for the error message.
        seen: Map of already-seen ``chat_id`` to the file it first appeared in.
            Mutated in place.

    Raises:
        ValueError: If ``chat_id`` is already in ``seen`` — the conflict the
            operator has to resolve by deleting the wrong file (`§D5`).
    """
    if chat_id in seen:
        raise ValueError(
            f"duplicate chat_id {chat_id} in {seen[chat_id]} and {filename}"
        )
    seen[chat_id] = filename


def _manifest_chat_paths(manifest: Path, data_dir: Path) -> list[Path]:
    """The export files one run kept, as its manifest names them.

    Args:
        manifest: A ``run_manifest_*.json`` path.
        data_dir: Directory holding the export files.

    Returns:
        list[Path]: One path per ``exported`` conversation.

    Raises:
        ValueError: If the manifest has no ``chats`` list, or names a file that
            is not under ``data_dir``. A corpus missing a conversation its own
            manifest claims must not be written as if it were whole.
            Also if the manifest itself does not exist.
        OSError: If the manifest cannot be read.
    """
    if not manifest.is_file():
        raise ValueError(f"{manifest} is not a file")
    record = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or not isinstance(record.get("chats"), list):
        # ValueError, not TypeError: `cmd_consolidate` turns it into exit 2.
        raise ValueError(f"{manifest.name} has no chats list")  # noqa: TRY004
    paths = [
        data_dir / Path(chat["file"]).name
        for chat in record["chats"]
        if chat["outcome"] == "exported"
    ]
    missing = [path.name for path in paths if not path.is_file()]
    if missing:
        raise ValueError(
            f"{manifest.name} names {len(missing)} file(s) that are not in "
            f"{data_dir}, the first being {missing[0]}"
        )
    return paths


def read_chat_files(data_dir: Path, manifest: Path | None = None) -> list[dict]:
    """Load the export files of one run, or every one, in a stable order.

    Files are read in ascending filename order so the corpus body is
    reproducible between runs.

    Args:
        data_dir: Directory holding the per-conversation export files.
        manifest: The run whose files to read, from :func:`select_manifest`.
            ``None`` reads every ``chat_*.json``, which is only unambiguous
            while no conversation was exported twice.

    Returns:
        list[dict]: One parsed export per file, in filename order, each with
        every field the file carried.

    Raises:
        ValueError: If two files carry the same ``chat_id`` (`§D5`), or if a
            file's ``schema_version`` is not ``writers.SCHEMA_VERSION`` (`§D6`),
            or if ``manifest`` is unusable (:func:`_manifest_chat_paths`).
        OSError: If ``data_dir`` or one of its files cannot be read.
    """
    present = list(data_dir.glob(CHAT_FILE_GLOB))
    chosen = present if manifest is None else _manifest_chat_paths(manifest, data_dir)
    if len(chosen) < len(present):
        logger.info(
            "Reading %s of %s export files: the rest are not in %s",
            len(chosen), len(present), manifest.name if manifest else "",
        )
    paths = sorted(chosen, key=lambda path: path.name)
    chats: list[dict] = []
    seen: dict[str, str] = {}
    for path in paths:
        chat = _load_chat_file(path)
        _register_chat_id(chat["chat_id"], path.name, seen)
        chats.append(chat)
    return chats


def _run_id_from_manifest_name(path: Path) -> str:
    """Extract the run id a manifest filename carries.

    The run id is not stored inside the manifest JSON; it is the variable part
    of the ``run_manifest_<run_id>.json`` name (`manifest.write_manifest`).

    Args:
        path: A ``run_manifest_*.json`` path.

    Returns:
        str: The run id, or the whole stem if the name lacks the expected
        prefix.
    """
    stem = path.stem
    if stem.startswith(MANIFEST_FILE_PREFIX):
        return stem[len(MANIFEST_FILE_PREFIX):]
    return stem


def select_manifest(data_dir: Path, from_manifest: Path | None) -> Path | None:
    """Which run manifest decides the corpus.

    Args:
        data_dir: Directory scanned when ``from_manifest`` is not given.
        from_manifest: An explicit manifest path, returned as given.

    Returns:
        Path | None: ``from_manifest`` if given; otherwise the newest
        ``run_manifest_*.json`` under ``data_dir`` by filename; otherwise None.
    """
    if from_manifest is not None:
        return from_manifest
    manifests = sorted(data_dir.glob(MANIFEST_FILE_GLOB), key=lambda path: path.name)
    return manifests[-1] if manifests else None


def describe_holes(manifest: Path) -> str:
    """What the run a corpus comes from is known to be missing.

    Args:
        manifest: A manifest :func:`read_chat_files` has already accepted.

    Returns:
        str: The reasons, comma separated, or ``""`` for a run with none. A
            field an older manifest does not carry counts as no reason.
    """
    record = json.loads(manifest.read_text(encoding="utf-8"))
    counts = record.get("counts") or {}
    reasons = [
        f"{counts[key]} {key}"
        for key in ("failed", "skipped", "truncated") if counts.get(key)
    ]
    unrecorded = (record.get("chats_enumerated") or 0) - len(record["chats"])
    if unrecorded > 0:
        reasons.append(f"{unrecorded} never recorded")
    if record.get("duplicate_titles"):
        reasons.append(f"{record['duplicate_titles']} shared title(s)")
    if record.get("enumeration", "converged") != "converged":
        reasons.append(f"chat list {record['enumeration']}")
    return ", ".join(reasons)


def resolve_source_run(data_dir: Path, from_manifest: Path | None) -> str:
    """Decide which run id the corpus header should credit as its source.

    Args:
        data_dir: Directory scanned for ``run_manifest_*.json`` when
            ``from_manifest`` is not given.
        from_manifest: An explicit manifest path. When provided, its filename
            supplies the run id and ``data_dir`` is not scanned.

    Returns:
        str: The run id from ``from_manifest`` if given; otherwise the run id
        of the most recent ``run_manifest_*.json`` under ``data_dir`` by
        filename; otherwise ``"unknown"``.
    """
    manifest = select_manifest(data_dir, from_manifest)
    return UNKNOWN_SOURCE_RUN if manifest is None else _run_id_from_manifest_name(manifest)


def build_header(chats: list[dict], source_run: str) -> dict:
    """Build the provenance header that precedes the conversation lines.

    ``chat_count`` is taken from ``chats`` here for convenience, but this
    value is not authoritative on its own: :func:`write_corpus` recomputes
    ``chat_count`` from the ``chats`` list it actually writes and overwrites
    whatever this function returned, so a header built from a different list
    than the one later passed to :func:`write_corpus` never reaches disk
    unreconciled (`§D2`).

    Args:
        chats: The conversations that will form the corpus body.
        source_run: The run id from :func:`resolve_source_run`.

    Returns:
        dict: ``record``, ``corpus_schema`` (``CORPUS_SCHEMA_VERSION``),
        ``chat_schema`` (``writers.SCHEMA_VERSION``), ``source_run``,
        ``generated_at`` (UTC ISO 8601) and ``chat_count`` (``len(chats)``).
    """
    return {
        "record": RECORD_HEADER,
        "corpus_schema": CORPUS_SCHEMA_VERSION,
        "chat_schema": SCHEMA_VERSION,
        "source_run": source_run,
        "generated_at": _utc_now_iso(),
        "chat_count": len(chats),
    }


def write_corpus(chats: list[dict], header: dict, out_path: Path) -> Path:
    """Write ``header`` then one line per conversation to ``out_path``.

    The header is written first, then the conversations in the order given,
    each as ``json.dumps(..., ensure_ascii=False)`` on its own line. The
    conversation dicts are written verbatim — nothing is flattened, trimmed or
    recomputed (`§D3`). Before serializing, ``header["chat_count"]`` is
    overwritten with ``len(chats)`` — the count of the lines actually written
    below it — so the header cannot disagree with the body it precedes,
    regardless of what ``chat_count`` the passed-in ``header`` already carried
    (`§D2`). ``header`` itself is not mutated; a corrected copy is written.

    A written line is delimited strictly by ``\\n``. A reader that counts
    lines with something other than iterating the open file (or splitting the
    text on ``\\n`` alone) can disagree with ``chat_count``: Python's
    ``str.splitlines()`` also breaks on U+2028/U+2029/U+0085, which
    ``ensure_ascii=False`` leaves unescaped inside a JSON string value and
    which a genuine WhatsApp message body can carry. Iterating the file
    object, or ``text.rstrip("\\n").split("\\n")``, is the correct read.

    Args:
        chats: The conversations to write, one per line, in order.
        header: The provenance header from :func:`build_header`. Its
            ``chat_count`` is not trusted; it is replaced with ``len(chats)``.
        out_path: Destination file. Its parent directory is created if absent.

    Returns:
        Path: ``out_path``.

    Raises:
        OSError: If the directory or file cannot be written.
    """
    corrected_header = {**header, "chat_count": len(chats)}
    ensure_private_dir(out_path.parent)
    parts = [json.dumps(corrected_header, ensure_ascii=False) + "\n"]
    for chat in chats:
        parts.append(json.dumps(chat, ensure_ascii=False) + "\n")
    write_private_text(out_path, "".join(parts))
    logger.info(
        "Wrote corpus to %s (1 header + %s conversation line(s), source_run=%s)",
        out_path,
        len(chats),
        corrected_header.get("source_run"),
    )
    return out_path
