import re
from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "staging", "production"]
_MODEL_ID = re.compile(r"^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*$")


class Settings(BaseSettings):
    """API configuration. Secrets are SecretStr so they never appear in reprs or logs."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "ZUVOORA Engage API"
    app_env: Environment = "development"
    log_level: str = "INFO"
    api_cors_origins: str = "http://localhost:3073"
    # Dashboard base URL, used for auth email redirects (must be in Supabase redirect allow-list).
    dashboard_url: str = "http://localhost:3073"

    # Supabase (dedicated Engage project). URL is not secret; the secret key is server-only.
    supabase_url: str | None = None
    supabase_secret_key: SecretStr | None = None
    supabase_jwt_audience: str = "authenticated"
    # Defaults to f"{supabase_url}/auth/v1" when unset.
    supabase_jwt_issuer: str | None = None
    # Legacy HS256 shared secret. Only honoured in development/test; asymmetric JWKS otherwise.
    supabase_jwt_legacy_secret: SecretStr | None = None
    jwks_cache_seconds: int = 600

    # Postgres connection as the least-privileged `engage_api` role.
    database_url: SecretStr | None = None
    db_pool_min_size: int = 1
    db_pool_max_size: int = 10
    # Fail fast in a database outage (Phase 6H drill): a request waits at most this long for a
    # pooled connection (psycopg_pool's default is 30 s), and a new connection gives up after
    # DB_CONNECT_TIMEOUT_SECONDS, so requests do not pile up and recovery is quick.
    db_pool_timeout_seconds: float = Field(default=10.0, ge=1, le=60)
    db_connect_timeout_seconds: int = Field(default=5, ge=1, le=60)

    openrouter_api_key: SecretStr | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # AI answering (Phase 3d, ADR-026/029). Off unless explicitly enabled. Model lists are
    # "primary,backup" OpenRouter ids, pinned (no "~...-latest" aliases).
    ai_enabled: bool = False
    # GLM 5.3 Flash was the planned standard backup, but it cannot run with reasoning disabled
    # (HTTP 400, verified 2026-11-22); reasoning tokens would add cost/latency, so GPT-6 Luna.
    ai_standard_models: str = "deepseek/deepseek-v4-flash,openai/gpt-6-luna"
    ai_complex_models: str = "deepseek/deepseek-v4.1-flash,openai/gpt-6-luna"
    ai_timeout_seconds: float = 20.0
    ai_max_output_tokens: int = Field(default=300, ge=50, le=800)
    # Founder-approved budgets in USD (ADR-026).
    ai_budget_tenant_daily_usd: Decimal = Decimal("0.20")
    ai_budget_global_daily_usd: Decimal = Decimal("0.50")
    ai_budget_global_monthly_usd: Decimal = Decimal("2.00")
    # Worst-case provider price, USD per million tokens; also sent as OpenRouter `max_price`.
    ai_max_prompt_usd_per_mtok: Decimal = Decimal("0.50")
    ai_max_completion_usd_per_mtok: Decimal = Decimal("1.00")
    # AI reading of photos/scanned PDFs uploaded by clinic staff (Phase 3g, ADR-041). Its own
    # switch (off by default); the same key, price ceiling and budgets as chat answers.
    # ZDR providers checked 2026-11-22.
    ai_vision_enabled: bool = False
    ai_vision_models: str = (
        "google/gemma-4-26b-a4b-it,mistralai/mistral-small-3.2-24b-instruct,openai/gpt-6-luna"
    )
    ai_vision_max_pages: int = Field(default=10, ge=1, le=20)
    ai_vision_max_output_tokens: int = Field(default=1500, ge=200, le=4000)
    ai_vision_timeout_seconds: float = Field(default=40.0, ge=5, le=120)
    # Pages read at the same time. Together with the timeout this bounds how long an upload can
    # take: ceil(max_pages / parallel) x timeout must stay within ai_vision_deadline_seconds,
    # which must stay below the 100-second limit of the Cloudflare proxy (Phase 6, R9).
    ai_vision_parallel: int = Field(default=5, ge=1, le=8)
    ai_vision_deadline_seconds: float = Field(default=85.0, ge=10, le=95)
    resend_api_key: SecretStr | None = None
    email_from: str | None = None
    # Transactional email (Phase 4a, ADR-033). "log" never sends (default outside production);
    # "resend" sends through the Resend API.
    email_delivery: Literal["log", "resend"] = "log"
    # Outside production, real sending is limited to these recipients: exact addresses or
    # "@domain" entries, comma-separated. Empty = nobody (everything suppressed).
    email_allowed_recipients: str = ""
    worker_poll_seconds: float = Field(default=5.0, ge=0.5, le=300)
    # ZubeVision inbox notified of new demo requests from the public website (no contact
    # details are included in the email). Unset = no notification; requests are still stored.
    demo_request_notify_email: str | None = Field(
        default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    # Public widget (Phase 3b). The token secret signs frame tickets and conversation tokens.
    widget_token_secret: SecretStr | None = None
    # Allow http:// embedding pages (any port) in frame-ancestors. Development/test only.
    widget_allow_http_frames: bool = False
    # Built widget assets (apps/widget/dist); defaults to the monorepo location.
    widget_dist_dir: str | None = None

    # Encrypts third-party credentials at rest (Phase 4b, ADR-034): 32 random bytes, base64url.
    # The previous key may be set during rotation so existing credentials stay readable.
    integrations_encryption_key: SecretStr | None = None
    integrations_encryption_key_previous: SecretStr | None = None
    calcom_api_url: str = "https://api.cal.com"
    # Public https base URL of this API (for provider webhooks). Unset or http: webhooks must be
    # added in the provider by hand (local development cannot receive provider webhooks).
    public_api_url: str | None = None

    # Domain verification (DNS TXT). Empty = the operating system's resolvers.
    dns_resolvers: str = ""
    dns_timeout_seconds: float = 4.0
    domain_verify_cooldown_seconds: int = 15

    # Reverse proxy (Phase 6, R2). Comma-separated addresses or networks (CIDR) whose
    # X-Forwarded-For header is trusted: the edge proxy and the dashboard server. Empty = trust
    # nobody (the direct peer is the visitor). Required in staging and production.
    forwarded_allow_ips: str = ""

    # Virus scanning of uploads with clamd (Phase 6, D5). Unset host = no scanner. When
    # required (always in staging and production) uploads are refused while it is unavailable.
    clamav_host: str | None = None
    clamav_port: int = Field(default=3310, ge=1, le=65535)
    clamav_timeout_seconds: float = Field(default=30.0, ge=1, le=120)
    malware_scan_required: bool = False

    # Calendly as a scheduling provider (Phase 6H, checklist item 45). Off unless set: Calendly has
    # not been tested live, so the pilot offers Cal.com only. When off, new Calendly connections are
    # refused; existing ones keep working.
    calendly_enabled: bool = False

    # Worker (Phase 6, R11). The heartbeat file is touched every loop; the container health check
    # reads it. Scheduled tasks (daily domain re-verification) run only in workers with
    # WORKER_RUN_SCHEDULES=true — set it on exactly one worker per environment.
    worker_heartbeat_file: str = "/tmp/engage-worker-heartbeat"  # noqa: S108 - container tmpfs
    worker_run_schedules: bool = True
    domain_recheck_every_seconds: int = Field(default=3600, ge=60, le=86400)
    # Operations check (Phase 6G, ADR-044), run with the scheduled tasks. Problems (backup missing
    # or shrunk, disk nearly full, dead jobs, close to the email allowance) are emailed at most once
    # a day to OPS_ALERT_EMAIL; unset = logged only. OPS_EXPECT_BACKUPS=true once backup.sh runs
    # for this environment, so "never backed up" is reported too.
    ops_alert_email: str | None = Field(
        default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    ops_expect_backups: bool = False

    @field_validator("forwarded_allow_ips")
    @classmethod
    def valid_proxy_addresses(cls, value: str) -> str:
        import ipaddress

        entries = [x.strip() for x in value.split(",") if x.strip()]
        for entry in entries:
            if entry == "*":
                continue  # rejected outside development/test by the deployment checks
            try:
                ipaddress.ip_network(entry, strict=False)
            except ValueError as exc:
                raise ValueError(f"not an IP address or network: {entry!r}") from exc
        return ",".join(entries)

    @field_validator("clamav_host", mode="before")
    @classmethod
    def blank_host_is_unset(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("supabase_url")
    @classmethod
    def strip_trailing_slash(cls, value: str | None) -> str | None:
        return value.rstrip("/") if value else value

    @field_validator("demo_request_notify_email", "ops_alert_email", mode="before")
    @classmethod
    def blank_is_unset(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("openrouter_api_key")
    @classmethod
    def blank_key_is_no_key(cls, value: SecretStr | None) -> SecretStr | None:
        return value if value is not None and value.get_secret_value().strip() else None

    @field_validator("ai_standard_models", "ai_complex_models", "ai_vision_models")
    @classmethod
    def pinned_model_list(cls, value: str) -> str:
        models = [x.strip() for x in value.split(",") if x.strip()]
        if not 1 <= len(models) <= 3:
            raise ValueError("give one primary model and at most two backups")
        for model in models:
            if not _MODEL_ID.match(model):
                raise ValueError(f"not a pinned OpenRouter model id: {model!r}")
        return ",".join(models)

    @model_validator(mode="after")
    def ai_settings_are_consistent(self) -> "Settings":
        uses_ai = self.ai_enabled or self.ai_vision_enabled
        if uses_ai and self.openrouter_api_key is None:
            raise ValueError("AI_ENABLED / AI_VISION_ENABLED require OPENROUTER_API_KEY")
        local_fake = self.app_env in {"development", "test"} and (
            self.openrouter_base_url.startswith(("http://127.0.0.1:", "http://localhost:"))
        )
        if uses_ai and not (self.openrouter_base_url.startswith("https://") or local_fake):
            raise ValueError("OPENROUTER_BASE_URL must use https")
        budgets = (
            self.ai_budget_tenant_daily_usd,
            self.ai_budget_global_daily_usd,
            self.ai_budget_global_monthly_usd,
        )
        if any(b < 0 for b in budgets) or not (
            self.ai_budget_tenant_daily_usd
            <= self.ai_budget_global_daily_usd
            <= self.ai_budget_global_monthly_usd
        ):
            raise ValueError("AI budgets must satisfy 0 <= tenant daily <= global daily <= monthly")
        rounds = -(-self.ai_vision_max_pages // self.ai_vision_parallel)
        if rounds * self.ai_vision_timeout_seconds > self.ai_vision_deadline_seconds:
            raise ValueError(
                "AI_VISION_MAX_PAGES / AI_VISION_PARALLEL rounds x AI_VISION_TIMEOUT_SECONDS must "
                "not exceed AI_VISION_DEADLINE_SECONDS"
            )
        return self

    @model_validator(mode="after")
    def email_settings_are_consistent(self) -> "Settings":
        if self.email_delivery == "resend":
            if self.resend_api_key is None or not self.email_from:
                raise ValueError("EMAIL_DELIVERY=resend requires RESEND_API_KEY and EMAIL_FROM")
        if self.app_env == "production" and self.email_allowed_recipients.strip():
            raise ValueError("EMAIL_ALLOWED_RECIPIENTS is a non-production safeguard only")
        return self

    @model_validator(mode="after")
    def integration_settings_are_consistent(self) -> "Settings":
        from app.services.secrets_box import SecretsBox, SecretsBoxError

        if self.integrations_encryption_key is not None:
            try:
                SecretsBox(
                    self.integrations_encryption_key.get_secret_value(),
                    self.integrations_encryption_key_previous.get_secret_value()
                    if self.integrations_encryption_key_previous
                    else None,
                )
            except SecretsBoxError as exc:
                raise ValueError(f"INTEGRATIONS_ENCRYPTION_KEY: {exc}") from exc
        if not self.calcom_api_url.startswith("https://") and self.app_env in {
            "staging",
            "production",
        }:
            raise ValueError("CALCOM_API_URL must use https")
        return self

    @property
    def email_allowlist(self) -> list[str] | None:
        """None = everyone (production); otherwise the allowed addresses/@domains."""
        if self.app_env == "production":
            return None
        return [x.strip().lower() for x in self.email_allowed_recipients.split(",") if x.strip()]

    def ai_tiers(self) -> dict[str, tuple[str, ...]]:
        return {
            "standard": tuple(self.ai_standard_models.split(",")),
            "complex": tuple(self.ai_complex_models.split(",")),
        }

    @model_validator(mode="after")
    def enforce_production_safety(self) -> "Settings":
        if self.app_env in {"staging", "production"}:
            missing = [
                name
                for name in (
                    "supabase_url",
                    "supabase_secret_key",
                    "database_url",
                    "widget_token_secret",
                    "integrations_encryption_key",
                )
                if getattr(self, name) is None
            ]
            if missing:
                raise ValueError(f"Missing required settings for {self.app_env}: {missing}")
            if self.supabase_jwt_legacy_secret is not None:
                raise ValueError(
                    "SUPABASE_JWT_LEGACY_SECRET is not allowed outside development/test"
                )
            if self.supabase_url and not self.supabase_url.startswith("https://"):
                raise ValueError("SUPABASE_URL must use https outside development/test")
            if self.widget_allow_http_frames:
                raise ValueError("WIDGET_ALLOW_HTTP_FRAMES is not allowed outside development/test")
            secret = self.widget_token_secret
            if secret is not None and len(secret.get_secret_value()) < 32:
                raise ValueError("WIDGET_TOKEN_SECRET must be at least 32 characters")
            if "*" in self.cors_origins:
                raise ValueError("Wildcard CORS origins are not allowed outside development/test")
            self._enforce_deployment_safety()
        return self

    def _enforce_deployment_safety(self) -> None:
        """Phase 6 (R2, R8, D5): settings that are easy to forget on a real server."""
        env = self.app_env
        if not self.dashboard_url.startswith("https://"):
            raise ValueError(f"DASHBOARD_URL must use https in {env}")
        if not self.cors_origins or any(not o.startswith("https://") for o in self.cors_origins):
            raise ValueError(f"API_CORS_ORIGINS must list https origins only in {env}")
        if not (self.public_api_url or "").startswith("https://"):
            raise ValueError(f"PUBLIC_API_URL must be set to an https URL in {env}")
        trusted = [x.strip() for x in self.forwarded_allow_ips.split(",") if x.strip()]
        if not trusted:
            raise ValueError(f"FORWARDED_ALLOW_IPS must list the reverse proxy in {env}")
        if "*" in trusted or any(x in {"0.0.0.0/0", "::/0"} for x in trusted):
            raise ValueError("FORWARDED_ALLOW_IPS must not trust every address")
        if not self.malware_scan_required or self.clamav_host is None:
            raise ValueError(f"MALWARE_SCAN_REQUIRED=true and CLAMAV_HOST are required in {env}")
        if env == "production" and self.email_delivery != "resend":
            raise ValueError("EMAIL_DELIVERY must be resend in production (emails would be lost)")

    @property
    def api_docs_enabled(self) -> bool:
        """Interactive API docs only on developer machines, never on a server (R14)."""
        return self.app_env in {"development", "test"}

    @property
    def trusted_proxies(self) -> list[str]:
        return [x.strip() for x in self.forwarded_allow_ips.split(",") if x.strip()]

    @property
    def cors_origins(self) -> list[str]:
        return [x.strip() for x in self.api_cors_origins.split(",") if x.strip()]

    @property
    def dns_nameservers(self) -> list[str]:
        return [x.strip() for x in self.dns_resolvers.split(",") if x.strip()]

    @property
    def jwt_issuer(self) -> str | None:
        if self.supabase_jwt_issuer:
            return self.supabase_jwt_issuer
        return f"{self.supabase_url}/auth/v1" if self.supabase_url else None

    @property
    def jwks_url(self) -> str | None:
        return f"{self.supabase_url}/auth/v1/.well-known/jwks.json" if self.supabase_url else None


@lru_cache
def get_settings() -> Settings:
    return Settings()
