"""Phase 6G: the hourly operations check and the operator alert email (real database)."""

from __future__ import annotations

import pytest

from app import worker
from app.config import get_settings
from tests.integration.test_worker import FakeSender, run

pytestmark = pytest.mark.integration


@pytest.fixture
def clean(admin_db):
    """Backup records and today's alert job are global: start and end each test without them."""

    def wipe():
        admin_db.execute("delete from app_private.backup_runs")
        admin_db.execute("delete from app_private.jobs where kind = 'ops_alert'")

    wipe()
    yield
    wipe()


def record_backup(admin_db, hours_ago: int, size: int = 5000) -> None:
    admin_db.execute(
        "insert into app_private.backup_runs (environment, started_at, finished_at, "
        "database_bytes, files_bytes, file_count, disk_used_percent, object_prefix) values "
        "('staging', now() - make_interval(hours => %s) - interval '4 minutes', "
        "now() - make_interval(hours => %s), %s, 0, 0, 35, 'staging/test')",
        (hours_ago, hours_ago, size),
    )


def test_missing_backup_is_emailed_to_the_operator_once_a_day(client, admin_db, clean, monkeypatch):
    monkeypatch.setattr(get_settings(), "ops_expect_backups", True)
    monkeypatch.setattr(get_settings(), "ops_alert_email", "ops@example.com")
    record_backup(admin_db, hours_ago=30)
    db = client.app.state.db
    assert "backup_missing" in worker.run_ops_check(db, get_settings())
    assert "backup_missing" in worker.run_ops_check(db, get_settings())  # the next hour

    sender = FakeSender()
    run(client, sender)
    alerts = [e for k, e in sender.sent if k.startswith("ops_alert/")]
    assert len(alerts) == 1
    assert alerts[0].to == ("ops@example.com",)
    assert "needs attention" in alerts[0].subject
    assert "No successful backup in the last 26 hours" in alerts[0].text


def test_a_recent_backup_is_not_reported(client, admin_db, clean, monkeypatch):
    monkeypatch.setattr(get_settings(), "ops_expect_backups", True)
    record_backup(admin_db, hours_ago=1)
    findings = worker.run_ops_check(client.app.state.db, get_settings())
    assert "backup_missing" not in findings and "backup_shrank" not in findings


def test_without_an_alert_address_the_finding_is_only_logged(client, admin_db, clean, monkeypatch):
    monkeypatch.setattr(get_settings(), "ops_expect_backups", True)
    monkeypatch.setattr(get_settings(), "ops_alert_email", None)
    assert "backup_missing" in worker.run_ops_check(client.app.state.db, get_settings())
    sender = FakeSender()
    run(client, sender)
    assert not [k for k, _ in sender.sent if k.startswith("ops_alert/")]
    status = admin_db.execute(
        "select status from app_private.jobs where kind = 'ops_alert'"
    ).fetchone()[0]
    assert status == "skipped"


def test_the_alert_never_carries_clinic_or_patient_data():
    from app.services.email_templates import ops_alert

    email = ops_alert(("ops@example.com",), "production", ["dead_jobs:2", "emails_today:85"])
    assert "2 background job(s) failed permanently" in email.text
    assert "85 emails have been sent today" in email.text
    assert "production" in email.subject


# ----- worker health for uptime monitoring (Phase 6H) -------------------------------------------
def test_worker_health_follows_the_database_heartbeat(client, admin_db):
    admin_db.execute("delete from app_private.worker_heartbeat")
    stale = client.get("/health/worker")
    assert stale.status_code == 503 and stale.json() == {"status": "stale"}

    assert worker.record_heartbeat(client.app.state.db) is True
    fresh = client.get("/health/worker")
    assert fresh.status_code == 200 and fresh.json() == {"status": "ok"}

    admin_db.execute(
        "update app_private.worker_heartbeat set seen_at = now() - interval '6 minutes'"
    )
    old = client.get("/health/worker")
    assert old.status_code == 503 and old.json() == {"status": "stale"}
    admin_db.execute("delete from app_private.worker_heartbeat")


def test_ai_budget_findings_are_explained_in_the_alert():
    from app.services.email_templates import ops_alert

    findings = ["ai_daily_budget:85", "ai_monthly_budget:90"]
    email = ops_alert(("ops@example.com",), "staging", findings)
    assert "85% of the platform's daily limit" in email.text
    assert "90% of the platform's monthly limit" in email.text
