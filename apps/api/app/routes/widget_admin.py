"""Widget settings for clinic staff (Phase 3b): view, enable/disable, greeting, rotate key.

Branding (ADR-047, all plans): brand colour (refused unless white or dark text is readable on it),
the chat button's text, and a logo that is virus-scanned and re-encoded in the isolated image
process before it is stored.
"""

from __future__ import annotations

import base64
import logging
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import BaseModel, Field

from app.content_schemas import Line
from app.db import Database
from app.deps import (
    ALL_ROLES,
    MANAGER_ROLES,
    get_db,
    get_principal,
    record_audit,
    tenant_transaction,
)
from app.errors import ApiError, forbidden
from app.routes.knowledge import _scan_for_malware
from app.schemas import StrictModel
from app.security.jwt import Principal
from app.services import branding
from app.services.extraction import UploadRejected, process_logo

log = logging.getLogger("engage.widget_admin")
MAX_LOGO_UPLOAD_BYTES = 2 * 1024 * 1024

router = APIRouter(prefix="/tenants/{tenant_id}/widget", tags=["widget settings"])


class WidgetOut(BaseModel):
    public_key: str
    enabled: bool
    greeting: str
    verified_hosts: list[str]
    brand_color: str | None = None
    on_brand: str | None = None
    launcher_label: str | None = None
    logo: str | None = None  # data:image/png;base64,…


class WidgetUpdateIn(StrictModel):
    enabled: bool | None = None
    greeting: Line | None = Field(default=None, min_length=1, max_length=300)
    # An empty string resets to the default (ZUVOORA navy, "Chat with us").
    brand_color: str | None = Field(default=None, max_length=7)
    launcher_label: str | None = Field(default=None, max_length=40)


def _logo_uri(data: bytes | None) -> str | None:
    return f"data:image/png;base64,{base64.b64encode(data).decode('ascii')}" if data else None


def _load(conn, tenant_id: uuid.UUID) -> WidgetOut:
    row = conn.execute(
        "select public_key, enabled, greeting, brand_color, launcher_label, logo_png "
        "from public.widget_configs where tenant_id = %s",
        (tenant_id,),
    ).fetchone()
    if row is None:
        raise ApiError(404, "not_found", "Resource not found.")
    logo = row.pop("logo_png")
    hosts = [
        r["hostname"]
        for r in conn.execute(
            "select hostname from public.tenant_domains where tenant_id = %s "
            "and verification_status = 'verified' and removed_at is null order by hostname",
            (tenant_id,),
        ).fetchall()
    ]
    on_brand = branding.text_on(row["brand_color"]) if row["brand_color"] else None
    return WidgetOut(**row, verified_hosts=hosts, on_brand=on_brand, logo=_logo_uri(logo))


def _branding_changes(body: WidgetUpdateIn) -> dict:
    changes: dict = {}
    if body.brand_color is not None:
        if body.brand_color.strip() == "":
            changes["brand_color"] = None
        else:
            try:
                color = branding.normalise(body.brand_color)
            except ValueError as exc:
                raise ApiError(422, "invalid_color", "Use a colour like #0b2258.") from exc
            if branding.text_on(color) is None:
                raise ApiError(
                    422,
                    "color_not_readable",
                    "Text would be hard to read on this colour. Choose a darker or a lighter "
                    f"colour, for example {branding.readable_shade(color)}.",
                )
            changes["brand_color"] = color
    if body.launcher_label is not None:
        label = " ".join(body.launcher_label.split())
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in label):
            raise ApiError(422, "invalid_label", "Use plain text for the button.")
        changes["launcher_label"] = label or None
    return changes


@router.get("", response_model=WidgetOut)
def get_widget(
    tenant_id: uuid.UUID,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> WidgetOut:
    with tenant_transaction(request, db, principal, tenant_id, ALL_ROLES) as (conn, _):
        return _load(conn, tenant_id)


@router.patch("", response_model=WidgetOut)
def update_widget(
    tenant_id: uuid.UUID,
    body: WidgetUpdateIn,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> WidgetOut:
    changes = body.model_dump(exclude_none=True, include={"enabled", "greeting"})
    changes |= _branding_changes(body)
    with tenant_transaction(request, db, principal, tenant_id, MANAGER_ROLES) as (conn, _):
        current = _load(conn, tenant_id)
        if changes.get("enabled") and not current.verified_hosts:
            raise ApiError(
                409,
                "no_verified_domain",
                "Verify at least one website domain before turning the chat on.",
            )
        if changes:
            assignments = ", ".join(f"{k} = %s" for k in changes)  # keys from a fixed model
            row = conn.execute(
                f"update public.widget_configs set {assignments} where tenant_id = %s "  # noqa: S608
                "returning tenant_id",
                (*changes.values(), tenant_id),
            ).fetchone()
            if row is None:
                raise forbidden()
            record_audit(
                conn,
                request,
                principal,
                "widget.updated",
                tenant_id=tenant_id,
                target_type="widget",
                target_id=tenant_id,
                metadata={k: v for k, v in changes.items() if k in ("enabled", "brand_color")}
                | ({"greeting_changed": True} if "greeting" in changes else {})
                | ({"label_changed": True} if "launcher_label" in changes else {}),
            )
        return _load(conn, tenant_id)


@router.post("/rotate-key", response_model=WidgetOut)
def rotate_key(
    tenant_id: uuid.UUID,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> WidgetOut:
    with tenant_transaction(request, db, principal, tenant_id, MANAGER_ROLES) as (conn, _):
        conn.execute("select app_private.rotate_widget_key(%s)", (tenant_id,))
        record_audit(
            conn,
            request,
            principal,
            "widget.key_rotated",
            tenant_id=tenant_id,
            target_type="widget",
            target_id=tenant_id,
        )
        return _load(conn, tenant_id)


@router.post("/logo", response_model=WidgetOut)
def upload_logo(
    tenant_id: uuid.UUID,
    request: Request,
    file: UploadFile = File(),
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> WidgetOut:
    """Set the clinic's logo: scanned, re-encoded to a small PNG without metadata, then stored."""
    # Authorise before reading or processing anything.
    with tenant_transaction(request, db, principal, tenant_id, MANAGER_ROLES) as (conn, _):
        _load(conn, tenant_id)
    data = file.file.read(MAX_LOGO_UPLOAD_BYTES + 1)
    if len(data) > MAX_LOGO_UPLOAD_BYTES:
        raise ApiError(413, "logo_too_large", "The logo must be smaller than 2 MB.")
    if not data:
        raise ApiError(422, "logo_empty", "Choose an image file.")
    try:
        _scan_for_malware(request, data)
        png = process_logo(data)
    except UploadRejected as rejected:
        log.warning("widget_logo_rejected reason=%s", rejected.code)
        raise ApiError(422, f"logo_{rejected.code}", rejected.message) from rejected
    with tenant_transaction(request, db, principal, tenant_id, MANAGER_ROLES) as (conn, _):
        row = conn.execute(
            "update public.widget_configs set logo_png = %s, logo_updated_at = %s "
            "where tenant_id = %s returning tenant_id",
            (png, datetime.now(UTC), tenant_id),
        ).fetchone()
        if row is None:
            raise forbidden()
        record_audit(
            conn, request, principal, "widget.logo_updated",
            tenant_id=tenant_id, target_type="widget", target_id=tenant_id,
            metadata={"bytes": len(png)},
        )
        return _load(conn, tenant_id)


@router.delete("/logo", response_model=WidgetOut)
def remove_logo(
    tenant_id: uuid.UUID,
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Database = Depends(get_db),
) -> WidgetOut:
    with tenant_transaction(request, db, principal, tenant_id, MANAGER_ROLES) as (conn, _):
        row = conn.execute(
            "update public.widget_configs set logo_png = null, logo_updated_at = null "
            "where tenant_id = %s returning tenant_id",
            (tenant_id,),
        ).fetchone()
        if row is None:
            raise forbidden()
        record_audit(
            conn, request, principal, "widget.logo_removed",
            tenant_id=tenant_id, target_type="widget", target_id=tenant_id,
        )
        return _load(conn, tenant_id)
