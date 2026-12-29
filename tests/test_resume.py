"""The `--resume` orchestration of a whole-account run.

`IMPLEMENTATION_PLAN.md` §D3: a resume re-enumerates the chat list rather than
trusting the journal for what still exists — the journal states what was done,
never what the chat list currently holds. This module drives `cmd_export_all`
itself, not `_export_every_chat` in isolation, because the property under test
is what `--resume` wires together: a journal already on disk from an earlier
pass, a fresh sweep over the same three conversations, and a manifest rebuilt
from the journal file (`_manifest_from_journal_file`) rather than assembled
only from what this pass attempted.

No browser. `_export_all_session` is replaced with a stand-in that calls
`_export_every_chat` directly, following the `monkeypatch` pattern of
`tests/test_export_all.py`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from whatsapp_chat_extractor import commands as cli
from whatsapp_chat_extractor.journal import (
    append_outcome,
    journal_path,
    open_journal,
    write_header,
)
from whatsapp_chat_extractor.manifest import exported, failed, now
from whatsapp_chat_extractor.writers import pseudonymous_chat_id

RUN_ID = "20260101T000000Z"
TITLES = ["Ana", "Beto", "Caro"]


def refs_for(titles: list[str]) -> list[dict]:
    """Build `ChatRef`-shaped entries the way `sweep_until_stable` would."""
    return [
        {"chat_id": pseudonymous_chat_id(title), "index": index}
        for index, title in enumerate(titles)
    ]


def an_args(**overrides: object) -> argparse.Namespace:
    """A parsed `export-all` command line, minimal enough to drive the walk."""
    defaults = {
        "settle_ms": 0, "limit": 0, "data_dir": Path("data"),
        "max_passes": 10, "stall_threshold": 3, "load_wait_ms": 0,
        "resume": "", "write_index": False, "renamed": False,
    }
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


def write_prior_pass(tmp_path: Path, titles: list[str]) -> Path:
    """Write a journal as if an earlier pass had already exported the first two.

    Args:
        tmp_path: Where the journal lives.
        titles: The three conversations, in enumeration order. Only the first
            two are recorded as `exported`; the third was never reached, as if
            the process had died before opening it.

    Returns:
        Path: The journal file written.
    """
    handle = open_journal(RUN_ID, data_dir=tmp_path)
    try:
        write_header(
            handle, run_id=RUN_ID, started_at=now(),
            chats_enumerated=len(titles), enumeration="converged", sweeps=1,
        )
        for position, title in enumerate(titles[:2]):
            append_outcome(handle, exported(
                pseudonymous_chat_id(title), index=position,
                completeness="unproven", message_count=3, file=f"{title}.json",
            ))
    finally:
        handle.close()
    return journal_path(RUN_ID, data_dir=tmp_path)


def write_prior_pass_with_a_failure_pending_retry(tmp_path: Path, titles: list[str]) -> Path:
    """Write a journal as if an earlier pass exported one chat and failed the next.

    Args:
        tmp_path: Where the journal lives.
        titles: The three conversations, in enumeration order. The first is
            recorded `exported`; the second is recorded `failed`, with no
            `exported` line for it yet, as if the earlier pass attempted it
            and lost. The third was never reached.

    Returns:
        Path: The journal file written.
    """
    handle = open_journal(RUN_ID, data_dir=tmp_path)
    try:
        write_header(
            handle, run_id=RUN_ID, started_at=now(),
            chats_enumerated=len(titles), enumeration="converged", sweeps=1,
        )
        append_outcome(handle, exported(
            pseudonymous_chat_id(titles[0]), index=0,
            completeness="unproven", message_count=3, file=f"{titles[0]}.json",
        ))
        append_outcome(handle, failed(
            pseudonymous_chat_id(titles[1]), index=1,
            reason="synthetic transient timeout",
        ))
    finally:
        handle.close()
    return journal_path(RUN_ID, data_dir=tmp_path)


@pytest.fixture
def browserless_run(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Stand up a browserless `cmd_export_all` world over `TITLES`.

    Installs `sweep_until_stable`, `_export_open_chat`, `open_chat_by_digest`
    and `_export_all_session` stand-ins following the `monkeypatch` pattern of
    `tests/test_export_all.py`.

    Args:
        monkeypatch: The pytest fixture used to install the stand-ins.

    Returns:
        list[str]: The `chat_id`s passed to `open_chat_by_digest`, in call
        order, updated live as `cmd_export_all` runs against this fixture.
    """
    monkeypatch.setattr(
        cli, "sweep_until_stable",
        lambda page, **kw: {
            "refs": refs_for(TITLES), "enumeration": "converged", "sweeps": 3,
        },
    )
    monkeypatch.setattr(
        cli, "_export_open_chat",
        lambda page, title, args: (
            {"completeness": "unproven", "messages": [1, 2, 3]},
            Path(f"{pseudonymous_chat_id(title)}.json"),
        ),
    )
    opened: list[str] = []

    def counting_open(page: object, ref: dict, **kw: object) -> str:
        opened.append(ref["chat_id"])
        return {pseudonymous_chat_id(t): t for t in TITLES}[ref["chat_id"]]

    monkeypatch.setattr(cli, "open_chat_by_digest", counting_open)
    monkeypatch.setattr(
        cli, "_export_all_session",
        lambda args, journal: cli._export_every_chat(object(), args, journal=journal),
    )
    return opened


def test_resume_reopens_only_the_unexported_chat_and_the_manifest_carries_all_three(
    tmp_path: Path, browserless_run: list[str],
) -> None:
    """C3: 2 of 3 already `exported` on disk; the resumed pass must not re-open them.

    `open_chat_by_digest` is called exactly once — for the third conversation —
    and the rebuilt manifest still names all three, because it is read back
    from the journal file rather than assembled only from what this pass
    attempted. The sweep still runs and still finds all three (`§D3`): the
    resume skips *opening* two chats, never the re-enumeration itself.
    """
    write_prior_pass(tmp_path, TITLES)

    exit_code = cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path))

    assert browserless_run == [pseudonymous_chat_id("Caro")]
    manifest_files = list(tmp_path.glob("run_manifest_*.json"))
    assert len(manifest_files) == 1
    manifest = json.loads(manifest_files[0].read_text(encoding="utf-8"))
    assert {chat["chat_id"] for chat in manifest["chats"]} == {
        pseudonymous_chat_id(title) for title in TITLES
    }
    assert manifest["counts"]["exported"] == 3
    assert manifest["chats_enumerated"] == 3
    assert exit_code == 0


def test_resume_retries_a_failed_chat_and_the_manifest_counts_it_once_as_exported(
    tmp_path: Path, browserless_run: list[str],
) -> None:
    """T-1: a conversation retried after failing must not be double counted.

    The journal accumulates, in write order, `exported` for the first
    conversation, `failed` for the second (from the pass this run resumes),
    and then — because this resumed pass reopens the second conversation and
    exports it successfully — a later `exported` line for that same second
    conversation. `_manifest_from_journal_file` must fold those two lines for
    the second conversation into one `exported` entry, so the manifest names
    it once, `counts["failed"]` reads `0`, and the run exits `0`. Replacing
    `standing_outcomes` with the identity function would keep both lines, so
    the manifest would carry the second conversation twice — once `failed`,
    once `exported` — and misreport a run that succeeded on retry as one that
    still has a failure in it.
    """
    write_prior_pass_with_a_failure_pending_retry(tmp_path, TITLES)

    exit_code = cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path))

    assert browserless_run == [
        pseudonymous_chat_id("Beto"), pseudonymous_chat_id("Caro"),
    ]
    manifest_files = list(tmp_path.glob("run_manifest_*.json"))
    manifest = json.loads(manifest_files[0].read_text(encoding="utf-8"))
    beto_id = pseudonymous_chat_id("Beto")
    beto_entries = [c for c in manifest["chats"] if c["chat_id"] == beto_id]
    assert len(beto_entries) == 1
    assert beto_entries[0]["outcome"] == "exported"
    assert manifest["counts"]["failed"] == 0
    assert exit_code == 0


def write_truncated_pass(tmp_path: Path) -> None:
    """A finished pass over `TITLES` in which the first chat was cut short."""
    with open_journal(RUN_ID, data_dir=tmp_path) as handle:
        write_header(
            handle, run_id=RUN_ID, started_at=now(),
            chats_enumerated=len(TITLES), enumeration="converged", sweeps=3,
        )
        for index, title in enumerate(TITLES):
            append_outcome(handle, exported(
                pseudonymous_chat_id(title), index=index, message_count=1,
                completeness="unproven" if index else "truncated",
                file=f"first_{index}.json",
            ))


def the_manifest(tmp_path: Path) -> dict:
    [path] = tmp_path.glob("run_manifest_*.json")
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_retries_only_the_truncated_chat(
    tmp_path: Path, browserless_run: list[str]
) -> None:
    """Sprint 013 F4: the run now reports 3, so a resume must be able to fix it."""
    write_truncated_pass(tmp_path)
    assert cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path)) == 0
    assert browserless_run == [pseudonymous_chat_id("Ana")]
    assert the_manifest(tmp_path)["counts"]["truncated"] == 0


def test_a_failed_retry_keeps_the_truncated_export(
    tmp_path: Path, browserless_run: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    write_truncated_pass(tmp_path)

    def not_found(page: object, ref: dict, **kw: object) -> str:
        raise LookupError("was not found in the chat list")

    monkeypatch.setattr(cli, "open_chat_by_digest", not_found)
    assert cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path)) == 3
    manifest = the_manifest(tmp_path)
    assert manifest["chats"][0]["file"] == "first_0.json"
    assert manifest["counts"]["exported"] == 3


def test_a_limit_does_not_record_an_exported_chat_as_skipped(
    tmp_path: Path, browserless_run: list[str]
) -> None:
    """Sprint 013 F5: the chat list reorders between passes, so a chat exported
    by the first can sit beyond `--limit` in the second."""
    path = write_prior_pass(tmp_path, TITLES)
    cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path, limit=1))
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    skipped_ids = [r["chat_id"] for r in lines if r.get("outcome") == "skipped"]
    assert skipped_ids == [pseudonymous_chat_id("Caro")]
    assert the_manifest(tmp_path)["counts"]["exported"] == 2


def test_a_shared_title_reaches_the_manifest_and_the_exit_code(
    tmp_path: Path, browserless_run: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sprint 013 F9, through the journal the manifest is rebuilt from."""
    monkeypatch.setattr(
        cli, "sweep_until_stable",
        lambda page, **kw: {
            "refs": refs_for(TITLES), "enumeration": "converged", "sweeps": 3,
            "duplicate_chat_ids": [pseudonymous_chat_id("Ana")],
        },
    )
    assert cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path)) == 3
    assert the_manifest(tmp_path)["duplicate_titles"] == 1


def resume_over(
    names: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    *, renamed: bool = False,
) -> int:
    """One pass over a chat list showing ``names``, repeats included."""
    shared = {pseudonymous_chat_id(name) for name in names if names.count(name) > 1}
    monkeypatch.setattr(
        cli, "sweep_until_stable",
        lambda page, **kw: {
            "refs": refs_for(list(dict.fromkeys(names))), "enumeration": "converged",
            "sweeps": 3, "duplicate_chat_ids": sorted(shared),
        },
    )
    return cli.cmd_export_all(
        an_args(resume=RUN_ID, data_dir=tmp_path, renamed=renamed)
    )


def test_renaming_a_namesake_and_resuming_exports_both(
    tmp_path: Path, browserless_run: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Gate 1 Q1: the digest of the shared title was already marked exported, so
    the conversation that kept the title was skipped and the run exited 0."""
    resume_over(["Ana", "Ana", "Caro"], tmp_path, monkeypatch)
    browserless_run.clear()
    renamed = resume_over(["Beto", "Ana", "Caro"], tmp_path, monkeypatch, renamed=True)
    assert renamed == 0
    assert browserless_run == [pseudonymous_chat_id("Beto"), pseudonymous_chat_id("Ana")]
    browserless_run.clear()
    assert resume_over(["Beto", "Ana", "Caro"], tmp_path, monkeypatch) == 0
    assert browserless_run == []


def test_a_run_that_dies_after_a_rename_is_not_whole(tmp_path: Path) -> None:
    """The outcome recorded under the shared title must not stand in for the
    conversation the second pass never reached."""
    ana = pseudonymous_chat_id("Ana")
    with open_journal(RUN_ID, data_dir=tmp_path) as handle:
        for shared, done, count in [([ana], "Ana", 1), ([], "Ana B", 2)]:
            write_header(
                handle, run_id=RUN_ID, started_at=now(), chats_enumerated=count,
                enumeration="converged", sweeps=3, duplicate_chat_ids=shared,
                renamed=not shared,
            )
            append_outcome(handle, exported(
                pseudonymous_chat_id(done), index=0, message_count=1,
                completeness="unproven", file=f"{done}.json",
            ))
    assert cli.cmd_recover(argparse.Namespace(run_id=RUN_ID, data_dir=tmp_path)) == 3


@pytest.mark.parametrize(("retried", "kept"), [(0, "first_0.json"), (9, "retry.json")])
def test_a_truncated_retry_never_shrinks_the_corpus(
    tmp_path: Path, browserless_run: list[str], monkeypatch: pytest.MonkeyPatch,
    retried: int, kept: str,
) -> None:
    """Gate 1 Q3: a retry that read nothing replaced a longer export."""
    write_truncated_pass(tmp_path)
    monkeypatch.setattr(
        cli, "_export_open_chat",
        lambda page, title, args: (
            {"completeness": "truncated", "messages": [0] * retried}, Path("retry.json")
        ),
    )
    assert cli.cmd_export_all(an_args(resume=RUN_ID, data_dir=tmp_path)) == 3
    assert the_manifest(tmp_path)["chats"][0]["file"] == kept


def test_a_shorter_retry_that_believes_itself_whole_does_not_replace_a_longer_one(
    tmp_path: Path, browserless_run: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Gate 2 R4. The chat stays truncated, so the next resume tries it again."""
    ana = pseudonymous_chat_id("Ana")
    with open_journal(RUN_ID, data_dir=tmp_path) as handle:
        write_header(
            handle, run_id=RUN_ID, started_at=now(), chats_enumerated=1,
            enumeration="converged", sweeps=3,
        )
        append_outcome(handle, exported(
            ana, index=0, message_count=5, completeness="truncated", file="long.json",
        ))
    for read, code, kept in [(1, 3, "long.json"), (5, 0, "retry.json")]:
        monkeypatch.setattr(
            cli, "_export_open_chat",
            lambda page, title, args, read=read: (
                {"completeness": "unproven", "messages": [0] * read}, Path("retry.json")
            ),
        )
        assert resume_over(["Ana"], tmp_path, monkeypatch) == code
        assert the_manifest(tmp_path)["chats"][0]["file"] == kept
    assert browserless_run == [ana, ana]
