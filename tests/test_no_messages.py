"""A harvest that reads no message is not a success (Sprint 013 F3).

Drives `harvest_history` itself against a page on which no selector matches,
which is what every conversation becomes when WhatsApp Web renames its nodes.
"""

from __future__ import annotations

import pytest

from whatsapp_chat_extractor import commands, export_one
from whatsapp_chat_extractor.history import harvest_history


class BlankPage:
    """A page where every selector misses."""

    def query_selector(self, selector: str) -> None:
        return None

    def query_selector_all(self, selector: str) -> list:
        return []


def test_a_page_with_no_message_rows_is_truncated_and_exits_incomplete() -> None:
    harvest = harvest_history(BlankPage())
    assert harvest["messages"] == []
    assert harvest["stopped_reason"] == "no_messages"
    assert harvest["completeness"] == "truncated"
    assert commands.report_completeness(harvest) == commands.EXIT_INCOMPLETE


def test_one_message_is_enough_for_an_ordinary_stall(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = {
        "message_id": "a", "sender": "me", "timestamp": "", "body": "x", "kind": "text",
    }
    monkeypatch.setattr(export_one, "collect_visible_rows", lambda page, **kw: [row])
    harvest = harvest_history(BlankPage())
    assert harvest["stopped_reason"] == "stalled"
    assert harvest["completeness"] == "unproven"
