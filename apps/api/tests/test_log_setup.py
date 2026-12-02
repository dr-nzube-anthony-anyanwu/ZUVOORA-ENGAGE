"""Outgoing-request URLs (which may carry personal data in query strings) are never logged."""

from __future__ import annotations

import logging

import httpx

from app.log_setup import QUIET_LOGGERS, configure_logging


def test_httpx_request_lines_are_not_logged(caplog):
    configure_logging("INFO")
    for name in QUIET_LOGGERS:
        assert logging.getLogger(name).getEffectiveLevel() >= logging.WARNING

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[])

    with caplog.at_level(logging.INFO), httpx.Client(transport=httpx.MockTransport(handler)) as c:
        # caplog lowers the root level only; the quiet loggers keep their own WARNING level.
        c.get("https://api.cal.com/v2/bookings", params={"attendeeEmail": "ada@example.com"})
    assert "attendeeEmail" not in caplog.text
    assert "ada%40example.com" not in caplog.text


def test_api_and_worker_use_the_quiet_setup():
    import app.main  # noqa: F401  (configures logging at import)
    from app import worker

    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
    assert "configure_logging(settings.log_level)" in open(worker.__file__, encoding="utf-8").read()
