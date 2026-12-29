"""What an escaped exception becomes at the command line."""

from __future__ import annotations

import argparse

import pytest
from playwright.sync_api import Error as PlaywrightError

from whatsapp_chat_extractor import __main__ as cli
from whatsapp_chat_extractor import session


def run_raising(exc: Exception, monkeypatch: pytest.MonkeyPatch) -> int:
    """Drive ``main`` through a command whose handler raises ``exc``."""
    def raises(args: argparse.Namespace) -> int:
        raise exc

    parser = argparse.ArgumentParser()
    parser.set_defaults(func=raises)
    monkeypatch.setattr(cli, "build_parser", lambda: parser)
    return cli.main([])


def test_a_browser_error_is_reported_without_its_message(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Gate 1 Q9: Playwright quotes page HTML, and so people's names."""
    error = PlaywrightError('resolved to <span title="Synthetic Name">')
    try:
        code = run_raising(error, monkeypatch)
    except PlaywrightError:
        pytest.fail("the message escaped in a traceback")
    assert code == 1
    assert "Browser error: Error" in caplog.text
    assert "Synthetic Name" not in caplog.text


def test_any_other_exception_still_escapes(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(KeyError):
        run_raising(KeyError("bug"), monkeypatch)


class FailingPage:
    """A page whose every answer is an error that quotes its HTML."""

    def evaluate(self, script: str) -> None:
        raise PlaywrightError('resolved to <span title="Synthetic Name">')

    def wait_for_selector(self, selector: str, timeout: int = 0) -> None:
        self.evaluate(selector)


def test_the_session_helpers_log_no_page_content(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Gate 2 R3."""
    assert session.resolve_timezone(FailingPage()) == ""
    with pytest.raises(TimeoutError):
        session.wait_until_ready(FailingPage(), timeout_ms=1)
    assert caplog.text.count("(Error)") == 2
    assert "Synthetic Name" not in caplog.text
