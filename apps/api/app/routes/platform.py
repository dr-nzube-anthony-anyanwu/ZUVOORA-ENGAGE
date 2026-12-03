"""Platform-admin routes (ZubeVision staff).

Require an active platform_admins row AND an MFA-verified session (aal2).
"""

import hashlib
import json
import re
import tempfile
import uuid
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import IO

import psycopg
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse

from app.db import Database
from app.deps import (
    get_auth_admin,
    get_db,
    get_object_archive,
    get_principal,
    platform_transaction,
    record_audit,
)
from app.errors import ApiError, not_found
from app.schemas import ConfirmClinicNameIn, CreatedTenantOut, CreateTenantIn, TenantOut
from app.security.jwt import Principal
from app.services.storage import ObjectArchive, StorageError
from app.services.supabase_admin import AuthAdminError, SupabaseAuthAdmin

router = APIRouter(prefix="/platform", tags=["platform"])

_TENANT_COLUMNS = (
    "id, legal_name, display_name, status::text as status, timezone, created_at, "
    "closed_at, delete_after"
)


@router.get("/tenants", response_model=list[TenantOut])
def list_tenants(
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> list[TenantOut]:
    with platform_transaction(request, db, principal) as conn:
        rows = conn.execute(
            f"select {_TENANT_COLUMNS} from public.tenants order by created_at desc limit 500"  # noqa: S608
        ).fetchall()
    return [TenantOut(**row) for row in rows]


@router.post("/tenants", response_model=CreatedTenantOut, status_code=status.HTTP_201_CREATED)
def create_tenant(
    body: CreateTenantIn,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
    auth_admin: SupabaseAuthAdmin = Depends(get_auth_admin),
) -> CreatedTenantOut:
    with platform_transaction(request, db, principal) as conn:
        tenant = conn.execute(
            f"""insert into public.tenants (legal_name, display_name, timezone, created_by)
                values (%s, %s, %s, %s) returning {_TENANT_COLUMNS}""",  # noqa: S608
            (body.legal_name, body.display_name, body.timezone, principal.user_id),
        ).fetchone()
        conn.execute("insert into public.clinic_profiles (tenant_id) values (%s)", (tenant["id"],))
        if body.plan_key:  # otherwise the database's default Essentials trial applies
            try:
                with conn.transaction():
                    conn.execute(
                        "update public.tenant_subscriptions set plan_key = %s, status = 'active', "
                        "current_period_end = null where tenant_id = %s",
                        (body.plan_key, tenant["id"]),
                    )
            except psycopg.errors.ForeignKeyViolation as exc:
                raise ApiError(422, "unknown_plan", "Unknown plan.") from exc

        owner_id = conn.execute(
            "select app_private.find_user_id_for_invite(%s, %s) as id",
            (tenant["id"], body.owner_email),
        ).fetchone()["id"]
        invited = False
        if owner_id is None:
            try:
                owner_id = auth_admin.invite_user(body.owner_email)
            except AuthAdminError as exc:
                raise ApiError(
                    502, "invite_failed", "The owner invitation could not be sent."
                ) from exc
            invited = True

        conn.execute(
            """insert into public.tenant_memberships (tenant_id, user_id, role, invited_by)
               values (%s, %s, 'owner', %s)""",
            (tenant["id"], owner_id, principal.user_id),
        )
        record_audit(
            conn, request, principal, "tenant.created",
            tenant_id=tenant["id"], target_type="tenant", target_id=tenant["id"],
            metadata={"owner_user_id": str(owner_id), "invitation_sent": invited},
        )
    return CreatedTenantOut(
        tenant=TenantOut(**tenant), owner_user_id=owner_id, owner_invited=invited
    )


def _set_status(
    request: Request, db: Database, principal: Principal, tenant_id: uuid.UUID, new_status: str
) -> TenantOut:
    with platform_transaction(request, db, principal) as conn:
        row = conn.execute(
            f"""update public.tenants set status = %s
                where id = %s and status <> 'closed' returning {_TENANT_COLUMNS}""",  # noqa: S608
            (new_status, tenant_id),
        ).fetchone()
        if row is None:
            raise not_found()
        record_audit(
            conn, request, principal,
            "tenant.suspended" if new_status == "suspended" else "tenant.reactivated",
            tenant_id=tenant_id, target_type="tenant", target_id=tenant_id,
        )
    return TenantOut(**row)


@router.post("/tenants/{tenant_id}/suspend", response_model=TenantOut)
def suspend_tenant(
    tenant_id: uuid.UUID,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> TenantOut:
    return _set_status(request, db, principal, tenant_id, "suspended")


@router.post("/tenants/{tenant_id}/reactivate", response_model=TenantOut)
def reactivate_tenant(
    tenant_id: uuid.UUID,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> TenantOut:
    return _set_status(request, db, principal, tenant_id, "active")


# ----- closing, deletion and export (ADR-046) ----------------------------------------------------
def _locked_tenant(conn: psycopg.Connection, tenant_id: uuid.UUID, confirm_name: str) -> dict:
    row = conn.execute(
        f"select {_TENANT_COLUMNS} from public.tenants where id = %s for update",  # noqa: S608
        (tenant_id,),
    ).fetchone()
    if row is None:
        raise not_found()
    if confirm_name.strip() != row["display_name"]:
        raise ApiError(
            422, "confirmation_mismatch", "Type the clinic's name exactly as shown to confirm."
        )
    return row


@router.post("/tenants/{tenant_id}/close", response_model=TenantOut)
def close_tenant(
    tenant_id: uuid.UUID,
    body: ConfirmClinicNameIn,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> TenantOut:
    """Close a clinic for good: access and chat stop now; data is deleted after 30 days."""
    with platform_transaction(request, db, principal) as conn:
        row = _locked_tenant(conn, tenant_id, body.confirm_name)
        if row["status"] == "closed":
            raise ApiError(409, "already_closed", "This clinic is already closed.")
        row = conn.execute(
            f"update public.tenants set status = 'closed' where id = %s "  # noqa: S608
            f"returning {_TENANT_COLUMNS}",
            (tenant_id,),
        ).fetchone()
        record_audit(
            conn, request, principal, "tenant.closed",
            tenant_id=tenant_id, target_type="tenant", target_id=tenant_id,
            metadata={"delete_after": row["delete_after"].isoformat()},
        )
    return TenantOut(**row)


@router.post("/tenants/{tenant_id}/delete-now", response_model=TenantOut)
def delete_tenant_now(
    tenant_id: uuid.UUID,
    body: ConfirmClinicNameIn,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> TenantOut:
    """Bring a closed clinic's deletion forward; the worker deletes it within the hour."""
    with platform_transaction(request, db, principal) as conn:
        row = _locked_tenant(conn, tenant_id, body.confirm_name)
        if row["status"] != "closed":
            raise ApiError(409, "not_closed", "Close the clinic before deleting it.")
        row = conn.execute(
            f"update public.tenants set delete_after = least(delete_after, now()) "  # noqa: S608
            f"where id = %s returning {_TENANT_COLUMNS}",
            (tenant_id,),
        ).fetchone()
        record_audit(
            conn, request, principal, "tenant.deletion_requested",
            tenant_id=tenant_id, target_type="tenant", target_id=tenant_id,
        )
    return TenantOut(**row)


_SAFE_NAME = re.compile(r"[^A-Za-z0-9._ -]+")
_SPOOL_BYTES = 32 * 1024 * 1024
_EXPORT_README = """ZUVOORA Engage data export

data.json         The clinic's records: profile, branches, services, FAQs, documents (with the
                  text extracted from each version), website domains, chat settings, team,
                  conversations with their messages, call-back requests, calendar connections
                  (without credentials), appointment types, appointments and subscription.
files/            The original uploaded documents, one folder per document and version.
files-index.json  Every file with its size and SHA-256 fingerprint.

This export contains personal data of patients and staff. Store it securely and delete it when it
is no longer needed.
"""


def _original_names(data: dict) -> dict[str, str]:
    names = {}
    for document in data.get("documents") or []:
        for version in document.get("versions") or []:
            if version.get("storage_path"):
                clean = _SAFE_NAME.sub("_", version.get("file_name") or "file").strip(" .")
                names[version["storage_path"]] = clean[:120] or "file"
    return names


def _stream(spool: IO[bytes]) -> Iterator[bytes]:
    try:
        while chunk := spool.read(64 * 1024):
            yield chunk
    finally:
        spool.close()


@router.get("/tenants/{tenant_id}/export")
def export_tenant(
    tenant_id: uuid.UUID,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
    archive: ObjectArchive = Depends(get_object_archive),
) -> StreamingResponse:
    """A ZIP of everything the clinic holds, for the clinic on request (also when closed)."""
    with platform_transaction(request, db, principal) as conn:
        data = conn.execute(
            "select app_private.platform_export_tenant(%s) as d", (tenant_id,)
        ).fetchone()["d"]
        if data is None:
            raise not_found()
        files = conn.execute(
            "select name, size from app_private.platform_tenant_files(%s)", (tenant_id,)
        ).fetchall()

    names = _original_names(data)
    index = []
    spool = tempfile.SpooledTemporaryFile(max_size=_SPOOL_BYTES)  # noqa: SIM115 - closed by _stream
    try:
        with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED) as archive_zip:
            archive_zip.writestr("README.txt", _EXPORT_README)
            archive_zip.writestr("data.json", json.dumps(data, indent=2, ensure_ascii=False))
            for item in files:
                content = archive.get(item["name"])
                if len(content) != item["size"]:
                    raise StorageError("size mismatch")
                member = f"files/{item['name']}/{names.get(item['name'], 'file')}"
                archive_zip.writestr(member, content)
                index.append({"path": member, "size": len(content),
                              "sha256": hashlib.sha256(content).hexdigest()})
            archive_zip.writestr("files-index.json", json.dumps({"files": index}, indent=2))
    except StorageError as exc:
        spool.close()
        raise ApiError(
            502, "export_failed", "A stored file could not be read. Please try again."
        ) from exc
    except BaseException:
        spool.close()
        raise
    size = spool.tell()
    spool.seek(0)

    with platform_transaction(request, db, principal) as conn:
        record_audit(
            conn, request, principal, "tenant.exported",
            tenant_id=tenant_id, target_type="tenant", target_id=tenant_id,
            metadata={"files": len(index), "bytes": size},
        )
    stamp = datetime.now(UTC).strftime("%Y%m%d")
    return StreamingResponse(
        _stream(spool),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="engage-export-{tenant_id}-{stamp}.zip"',
            "Content-Length": str(size),
            "Cache-Control": "no-store",
        },
    )
