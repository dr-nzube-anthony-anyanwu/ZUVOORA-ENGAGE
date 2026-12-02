"""Phase 6 (R17, D12, ADR-045): the worker deletes personal data past its retention period."""

from __future__ import annotations

import logging
import uuid

import pytest

from app import worker

pytestmark = pytest.mark.integration

SECRET_TEXT = "retention-test private question"


def conversation(admin_db, tenant_id: str, months_ago: int) -> str:
    """A conversation with one visitor message, last active `months_ago` months ago."""
    conversation_id = str(uuid.uuid4())
    admin_db.execute(
        "insert into public.conversations (id, tenant_id) values (%s, %s)",
        (conversation_id, tenant_id),
    )
    admin_db.execute(
        "insert into public.messages (tenant_id, conversation_id, role, content) "
        "values (%s, %s, 'visitor', %s)",
        (tenant_id, conversation_id, SECRET_TEXT),
    )
    # Test setup only: back-date it (the trigger rightly forbids this for everyone). The ALTERs
    # and the update commit together, so no other session sees the trigger disabled.
    with admin_db.transaction():
        admin_db.execute("alter table public.conversations disable trigger user")
        admin_db.execute(
            "update public.conversations set last_message_at = now() - make_interval(months => %s),"
            " started_at = now() - make_interval(months => %s) where id = %s",
            (months_ago, months_ago, conversation_id),
        )
        admin_db.execute("alter table public.conversations enable trigger user")
    return conversation_id


def exists(admin_db, conversation_id: str) -> bool:
    return (
        admin_db.execute(
            "select 1 from public.conversations where id = %s", (conversation_id,)
        ).fetchone()
        is not None
    )


def test_worker_deletes_conversations_after_12_months(client, world, admin_db, caplog):
    old = conversation(admin_db, world.tenant_a, months_ago=13)
    recent = conversation(admin_db, world.tenant_a, months_ago=11)

    with caplog.at_level(logging.INFO, logger=worker.log.name):
        counts = worker.purge_expired_data(client.app.state.db)

    assert counts["conversations"] >= 1
    assert set(counts) == {"conversations", "appointments", "provider_events", "audit_events"}
    assert not exists(admin_db, old)
    assert exists(admin_db, recent)
    remaining = admin_db.execute(
        "select count(*) as n from public.messages where conversation_id = %s", (old,)
    ).fetchone()
    assert remaining[0] == 0
    # Counts only: the log never carries what was deleted.
    assert "retention_purge" in caplog.text
    assert SECRET_TEXT not in caplog.text


def test_purge_failure_is_logged_not_fatal(caplog):
    class BrokenDb:
        def jobs_transaction(self):
            raise RuntimeError("database unreachable")

    with caplog.at_level(logging.ERROR, logger=worker.log.name):
        assert worker.purge_expired_data(BrokenDb()) == {}
    assert "retention_purge_failed" in caplog.text
