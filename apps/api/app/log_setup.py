"""Logging for the API and the worker: one format, and no third-party request logs.

httpx (and httpcore) log every outgoing request at INFO, including the full URL with its query
string. Some provider calls carry personal data in the query string (Cal.com booking lookups
use `attendeeEmail=`; Supabase invitations a `redirect_to` address), so those loggers are held
at WARNING: errors still appear, routine requests never do (checklist item 31).
"""

from __future__ import annotations

import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
QUIET_LOGGERS = ("httpx", "httpcore")


def configure_logging(level: str) -> None:
    logging.basicConfig(level=level.upper(), format=LOG_FORMAT)
    for name in QUIET_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
