"""No sequence of passes loses a conversation and reports success.

Gate rounds 1 to 3 each found one sequence that did (Q1, R1, T1), so the
property is checked over every combination within a stated subset instead of
over the sequences found so far. Three passes at most, each of which may die,
over one of two lists:

* A pair of namesakes seen side by side by some pass before one is renamed. The
  pair no pass ever saw is the lower bound `ADR-0008` D3 accepts.
* Three unrelated chats, the first of which may be deleted or retitled between
  passes, with and without `--limit`.

Left out: failed and truncated chats, which `tests/test_resume.py` covers one
by one, several pairs at once, and `--renamed` given before the rename.
"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import os
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import NamedTuple

import pytest

from whatsapp_chat_extractor import commands as cli
from whatsapp_chat_extractor.writers import pseudonymous_chat_id

RUN_ID = "20260101T000000Z"
EVERYONE = {"first", "second", "other"}


@pytest.fixture(autouse=True)
def quiet() -> Iterator[None]:
    """Capturing the log of thousands of runs takes longer than the runs."""
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


class Pass(NamedTuple):
    """One `export-all` over the list."""

    side_by_side: bool
    opens: str
    dies_after: int | None
    says_renamed: bool


class Dies(Exception):
    """The session was lost."""


def the_passes(*, renamed: bool) -> list[Pass]:
    """Every pass possible before, or after, one namesake is renamed."""
    # A pass cannot die after its last chat: the list holds three once the
    # namesake is renamed and two before.
    if renamed:
        return [
            Pass(False, "", death, said)
            for death in (None, 0, 1, 2) for said in (True, False)
        ]
    return [
        Pass(seen, opens, death, False)
        for seen in (True, False) for opens in ("first", "second")
        for death in (None, 0, 1)
    ]


def the_sequences(before: int) -> list[tuple[Pass, ...]]:
    """Each sequence of three passes with the rename before number ``before``."""
    steps = [the_passes(renamed=n >= before) for n in range(3)]
    return list(itertools.product(*steps))


def run_pass(
    step: Pass, *, renamed: str, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> int:
    """Drive the real command over a list where ``renamed`` is now "Ana B"."""
    people = {"Ana": step.opens, "Caro": "other"}
    if renamed:
        kept = "second" if renamed == "first" else "first"
        people = {"Ana B": renamed, "Ana": kept, "Caro": "other"}
    return drive(
        people, data_dir=data_dir, monkeypatch=monkeypatch, dies_after=step.dies_after,
        says_renamed=step.says_renamed,
        shared=[pseudonymous_chat_id("Ana")] if step.side_by_side else [],
    )


def drive(
    people: dict[str, str], *, data_dir: Path, monkeypatch: pytest.MonkeyPatch,
    dies_after: int | None, limit: int = 0, says_renamed: bool = False,
    shared: Sequence[str] = (),
) -> int:
    """One resume over a list of title to person, then `recover` if it died."""
    by_id = {pseudonymous_chat_id(title): who for title, who in people.items()}
    enumerated = {
        "refs": [{"chat_id": c, "index": i} for i, c in enumerate(by_id)],
        "enumeration": "converged", "sweeps": 3, "duplicate_chat_ids": list(shared),
    }
    opened: list[str] = []

    def opener(page: object, ref: dict, **kw: object) -> str:
        if len(opened) == dies_after:
            raise Dies
        opened.append(ref["chat_id"])
        return by_id[ref["chat_id"]]

    monkeypatch.setattr(cli, "sweep_until_stable", lambda page, **kw: enumerated)
    monkeypatch.setattr(cli, "open_chat_by_digest", opener)
    args = argparse.Namespace(
        settle_ms=0, limit=limit, data_dir=data_dir, resume=RUN_ID, write_index=False,
        renamed=says_renamed, run_id=RUN_ID,
    )
    try:
        return cli.cmd_export_all(args)
    except Dies:
        return cli.cmd_recover(args)


@pytest.fixture
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """Export each person to a file named after them, without syncing to disk."""
    monkeypatch.setattr(os, "fsync", lambda fd: None)
    monkeypatch.setattr(
        cli, "_export_all_session",
        lambda args, journal: cli._export_every_chat(object(), args, journal=journal),
    )
    monkeypatch.setattr(
        cli, "_export_open_chat",
        lambda page, who, args: ({"completeness": "unproven", "messages": [1]}, Path(who)),
    )


def exported_files(data_dir: Path) -> set[str]:
    """The files the run's manifest claims."""
    [manifest] = data_dir.glob("run_manifest_*.json")
    chats = json.loads(manifest.read_text(encoding="utf-8"))["chats"]
    return {chat["file"] for chat in chats if chat["outcome"] == "exported"}


@pytest.mark.parametrize(
    ("before", "who"),
    [(1, "first"), (1, "second"), (2, "first"), (2, "second"), (3, "nobody")],
)
def test_no_sequence_of_passes_hides_a_missing_namesake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_browser: None,
    before: int, who: str,
) -> None:
    lost, whole = [], 0
    for number, passes in enumerate(the_sequences(before)):
        if not any(step.side_by_side for step in passes[:before]):
            continue
        data_dir, seen = tmp_path / str(number), False
        for position, step in enumerate(passes):
            code = run_pass(
                step, renamed=who if position >= before else "",
                data_dir=data_dir, monkeypatch=monkeypatch,
            )
            seen = seen or step.side_by_side
            if code != 0 or not seen:
                continue
            whole += 1
            if exported_files(data_dir) != EVERYONE:
                lost.append((position, passes))
    assert lost == []
    # With nobody renamed no pass may ever claim to be whole.
    assert (whole > 0) == (who != "nobody")


@pytest.mark.parametrize("first_becomes", ["deleted", "retitled"])
def test_no_change_of_the_list_hides_a_chat_never_reached(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_browser: None,
    first_becomes: str,
) -> None:
    """Gate 3 T1: the outcome of a chat that left the list filled the count of
    one the run never got to, so `recover` answered 0."""
    listed = {"Before": "first", "Beto": "second", "Caro": "third"}
    changed = {"Beto": "second", "Caro": "third"}
    if first_becomes == "retitled":
        changed = {"After": "first", **changed}
    steps = list(itertools.product((None, 0, 1, 2), (0, 1)))
    lost, whole = [], 0
    for number, (change_at, *passes) in enumerate(
        itertools.product((1, 2), steps, steps, steps)
    ):
        data_dir = tmp_path / str(number)
        for position, (death, limit) in enumerate(passes):
            people = listed if position < change_at else changed
            code = drive(
                people, data_dir=data_dir, monkeypatch=monkeypatch,
                dies_after=death, limit=limit,
            )
            # A limited pass names what it left out and is not a failure.
            if code != 0 or limit:
                continue
            whole += 1
            if not set(people.values()) <= exported_files(data_dir):
                lost.append((change_at, passes[: position + 1]))
    assert lost == []
    assert whole > 0
