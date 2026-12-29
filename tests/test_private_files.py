"""Files under ``data/`` are owner-only and never half written (Sprint 013 F10).

The umask is forced to `0o022` so the test fails on code that leaves the mode to
it, whatever the machine running the suite uses.
"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator
from pathlib import Path

import pytest

from whatsapp_chat_extractor import writers
from whatsapp_chat_extractor.consolidate import build_header, write_corpus
from whatsapp_chat_extractor.journal import open_journal
from whatsapp_chat_extractor.manifest import (
    build_manifest,
    open_chat_index_journal,
    write_manifest,
)


@pytest.fixture(autouse=True)
def common_umask() -> Iterator[None]:
    previous = os.umask(0o022)
    yield
    os.umask(previous)


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def an_export() -> dict:
    return writers.build_export(
        chat_title="Ana", messages=[], completeness="unproven",
        stopped_reason="stalled",
    )


def test_every_file_and_the_new_directory_are_owner_only(tmp_path: Path) -> None:
    root = tmp_path / "data"
    writers.write_chat_export(an_export(), data_dir=root)
    open_journal("r", data_dir=root).close()
    open_chat_index_journal("r", data_dir=root).close()
    manifest = build_manifest(
        [], started_at="t", chats_enumerated=0, enumeration="converged", sweeps=3
    )
    write_manifest(manifest, data_dir=root, run_id="r")
    write_corpus([], build_header([], "r"), root / "corpus_r.ndjson")

    files = sorted(root.iterdir())
    assert len(files) == 5
    assert {path.name: oct(mode(path)) for path in files} == {
        path.name: "0o600" for path in files
    }
    assert mode(root) == 0o700


def test_an_existing_directory_keeps_the_mode_the_operator_gave_it(
    tmp_path: Path,
) -> None:
    root = tmp_path / "shared"
    root.mkdir()
    root.chmod(0o755)
    writers.write_chat_export(an_export(), data_dir=root)
    assert mode(root) == 0o755


def test_a_crash_before_the_rename_leaves_the_previous_file_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "chat_a.json"
    writers.write_private_text(path, "whole")

    def crash(descriptor: int) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(writers.os, "fsync", crash)
    with pytest.raises(OSError, match="disk full"):
        writers.write_private_text(path, "replacement")
    assert path.read_text(encoding="utf-8") == "whole"
    assert list(tmp_path.glob("chat_*.json")) == [path]


def test_login_creates_the_data_and_profile_directories_owner_only(
    tmp_path: Path,
) -> None:
    """Gate 1 Q5: the documented first command made both readable by everyone."""
    from whatsapp_chat_extractor.session import ensure_profile_dir

    data = tmp_path / "data"
    profile = ensure_profile_dir(data / "browser_profile")
    modes = [stat.S_IMODE(path.stat().st_mode) for path in (data, profile)]
    assert modes == [0o700, 0o700]
