"""ADR-046: clinic export, closing and deletion through the real API, database and local Storage."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile

import pytest

from app import worker
from tests import samples
from tests.integration.test_knowledge_api import object_exists, storage_path, uploaded

pytestmark = pytest.mark.integration


def name_of(admin_db, tenant_id: str) -> str:
    return admin_db.execute(
        "select display_name from public.tenants where id = %s", (tenant_id,)
    ).fetchone()[0]


def platform(path: str) -> str:
    return f"/api/v1/platform/tenants{path}"


@pytest.fixture
def clinic(client, world, gotrue):
    """A throwaway clinic per test: closing the shared `world` clinics would break later tests."""
    owner = gotrue.create_user("closure-owner")
    response = client.post(
        "/api/v1/platform/tenants",
        headers=world.platform_admin.auth_mfa,
        json={"legal_name": "Closing Clinic Test Ltd", "display_name": "Closing Clinic",
              "owner_email": owner.email, "plan_key": "full_zuvoora"},
    )
    assert response.status_code == 201, response.text
    tenant_id = response.json()["tenant"]["id"]
    world.created_tenants.append(tenant_id)  # removed with its files by the session teardown
    return tenant_id, owner


def audit_actions(admin_db, tenant_id: str) -> list[str]:
    return [row[0] for row in admin_db.execute(
        "select action from public.audit_events where tenant_id = %s order by id", (tenant_id,)
    ).fetchall()]


def test_export_holds_the_records_and_the_original_files(client, world, admin_db, clinic):
    tenant, owner = clinic
    version = uploaded(client, owner, tenant)["versions"][0]
    conversation = admin_db.execute(
        "insert into public.conversations (tenant_id) values (%s) returning id", (tenant,)
    ).fetchone()[0]
    admin_db.execute(
        "insert into public.messages (tenant_id, conversation_id, role, content) "
        "values (%s, %s, 'visitor', 'Do you test children?')",
        (tenant, conversation),
    )

    # Only an MFA-verified platform admin may export.
    assert client.get(platform(f"/{tenant}/export"),
                      headers=owner.auth).status_code == 403
    assert client.get(platform(f"/{tenant}/export"),
                      headers=world.platform_admin.auth).status_code == 403

    response = client.get(platform(f"/{tenant}/export"),
                          headers=world.platform_admin.auth_mfa)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/zip"
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        data = json.loads(archive.read("data.json"))
        index = json.loads(archive.read("files-index.json"))["files"]
        assert data["clinic"]["id"] == tenant
        assert data["conversations"][0]["messages"][0]["content"] == "Do you test children?"
        assert {m["role"] for m in data["team"]} >= {"owner"}
        path = storage_path(admin_db, version["id"])
        member = f"files/{path}/hours.pdf"
        assert archive.read(member) == samples.pdf()
        assert index == [{"path": member, "size": len(samples.pdf()),
                          "sha256": hashlib.sha256(samples.pdf()).hexdigest()}]
        assert "README.txt" in archive.namelist()
        assert "credential_ciphertext" not in archive.read("data.json").decode()
    assert "tenant.exported" in audit_actions(admin_db, tenant)


def test_closing_needs_the_exact_name_and_is_final(client, world, admin_db, clinic):
    tenant, owner = clinic
    name = name_of(admin_db, tenant)
    headers = world.platform_admin.auth_mfa

    wrong = client.post(platform(f"/{tenant}/close"), headers=headers,
                        json={"confirm_name": name + " typo"})
    assert wrong.status_code == 422
    assert wrong.json()["error"]["code"] == "confirmation_mismatch"
    assert client.post(platform(f"/{tenant}/close"), headers=owner.auth,
                       json={"confirm_name": name}).status_code == 403

    closed = client.post(platform(f"/{tenant}/close"), headers=headers,
                         json={"confirm_name": name})
    assert closed.status_code == 200, closed.text
    body = closed.json()
    assert body["status"] == "closed"
    assert body["closed_at"] and body["delete_after"]

    # Staff lose access at once; the clinic cannot be reopened or closed twice.
    assert client.get(f"/api/v1/tenants/{tenant}",
                      headers=owner.auth).status_code in (403, 404)
    assert client.post(platform(f"/{tenant}/reactivate"),
                       headers=headers).status_code == 404
    again = client.post(platform(f"/{tenant}/close"), headers=headers,
                        json={"confirm_name": name})
    assert again.status_code == 409
    assert "tenant.closed" in audit_actions(admin_db, tenant)

    # Nothing is deleted before the date.
    assert worker.delete_closed_tenants(client.app.state.db, client.app.state.object_store) == 0
    assert name_of(admin_db, tenant) == name


def test_worker_deletes_a_closed_clinic_and_its_files(client, world, admin_db, clinic):
    tenant, owner = clinic
    version = uploaded(client, owner, tenant)["versions"][0]
    path = storage_path(admin_db, version["id"])
    other = uploaded(client, world.b_owner, world.tenant_b, title="Clinic B hours")["versions"][0]
    other_path = storage_path(admin_db, other["id"])
    headers = world.platform_admin.auth_mfa
    name = name_of(admin_db, tenant)

    early = client.post(platform(f"/{world.tenant_b}/delete-now"), headers=headers,
                        json={"confirm_name": name_of(admin_db, world.tenant_b)})
    assert early.status_code == 409  # an active clinic must be closed first

    assert client.post(platform(f"/{tenant}/close"), headers=headers,
                       json={"confirm_name": name}).status_code == 200
    now = client.post(platform(f"/{tenant}/delete-now"), headers=headers,
                      json={"confirm_name": name})
    assert now.status_code == 200, now.text

    assert worker.delete_closed_tenants(client.app.state.db, client.app.state.object_store) == 1

    assert admin_db.execute("select count(*) from public.tenants where id = %s",
                            (tenant,)).fetchone()[0] == 0
    assert not object_exists(admin_db, path)
    assert object_exists(admin_db, other_path)  # another clinic's file is untouched
    assert audit_actions(admin_db, tenant)[-2:] == [
        "tenant.deletion_requested", "tenant.deleted"]
