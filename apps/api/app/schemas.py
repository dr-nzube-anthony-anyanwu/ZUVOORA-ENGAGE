"""Request/response models. Requests forbid unknown fields so clients cannot smuggle
tenant_id, role, status or other authorisation-relevant fields into a payload."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal
from zoneinfo import available_timezones

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Role = Literal["owner", "admin", "receptionist", "viewer"]
TenantStatus = Literal["pending", "active", "suspended", "closed"]

_TIMEZONES = frozenset(available_timezones())


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ----- requests -------------------------------------------------------------------------------
class InviteMemberIn(StrictModel):
    email: EmailStr
    role: Role


class UpdateMemberRoleIn(StrictModel):
    role: Role


class CreateTenantIn(StrictModel):
    legal_name: str = Field(min_length=2, max_length=200)
    display_name: str = Field(min_length=2, max_length=120)
    timezone: str = Field(default="Africa/Lagos", max_length=64)
    owner_email: EmailStr
    # Phase 5: the starting plan (default: an Essentials trial created by the database).
    plan_key: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_]{1,40}$")

    @field_validator("timezone")
    @classmethod
    def valid_timezone(cls, value: str) -> str:
        if value not in _TIMEZONES:
            raise ValueError("unknown IANA timezone")
        return value


# ----- responses ------------------------------------------------------------------------------
class MembershipSummary(BaseModel):
    tenant_id: uuid.UUID
    role: Role
    membership_active: bool
    tenant_display_name: str | None
    tenant_status: TenantStatus | None
    accessible: bool


class MeOut(BaseModel):
    user_id: uuid.UUID
    email: str | None
    mfa_verified: bool
    is_platform_admin: bool
    memberships: list[MembershipSummary]


class TenantOut(BaseModel):
    id: uuid.UUID
    legal_name: str
    display_name: str
    status: TenantStatus
    timezone: str
    created_at: datetime
    closed_at: datetime | None = None
    delete_after: datetime | None = None


class ConfirmClinicNameIn(StrictModel):
    """A destructive platform action must name the clinic exactly (ADR-046)."""

    confirm_name: str = Field(min_length=1, max_length=120)


class TenantDetailOut(BaseModel):
    tenant: TenantOut
    my_role: Role


class MemberOut(BaseModel):
    membership_id: uuid.UUID
    user_id: uuid.UUID
    email: str | None
    role: Role
    is_active: bool
    created_at: datetime
    revoked_at: datetime | None


class CreatedTenantOut(BaseModel):
    tenant: TenantOut
    owner_user_id: uuid.UUID
    owner_invited: bool
