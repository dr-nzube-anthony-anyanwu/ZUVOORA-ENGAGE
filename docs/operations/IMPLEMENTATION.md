# Implementation Tracker

The record of what has been built, how it was verified and what remains. An item is marked
complete only after it has actually been verified; each entry names the commands, test suites
and results it is based on. Architecture decisions are referenced as ADR-nnn
(`docs/decisions/DECISION_LOG.md`).

## Status at a glance (2026-12-05)

| Phase | Scope | Status |
|---|---|---|
| 0 | Environment and repository validation | Accepted 2026-11-20 |
| 1 | Secure foundation: auth, tenancy, RBAC, RLS, audit | Accepted 2026-11-21 |
| 2 | Clinic administration: content, domains, documents, team, dashboard | Accepted 2026-11-21 |
| 3 | Widget, answering, AI, evaluation, inbox; 3g document AI | Accepted 2026-11-22 (3g added and verified the same day) |
| 4 | Scheduling, booking, webhooks, reminders, email | Accepted 2026-11-22 |
| 5 | Plans, entitlements, metering, quotas, analytics | Accepted 2026-11-22 |
| 6 | Hardening, deployment, monitoring, backups, legal review, pilot | **In progress.** 6A–6I complete: staging fully exercised, security-tested, backed up and restore-drilled; production live since 2026-12-02 (now `v0.6.18`, synthetic data only), restore and rotation drills passed, security checklist signed by the founder for synthetic data (2026-12-03). Since then: retention, clinic closure and export, branding and idle sign-out, the pilot pack (2026-12-04), professional email, the published privacy notices (v0.6.17) and chat panels that fold away (v0.6.18), all 2026-12-05. Decision D6 amended and the checklist signed a second time on 2026-12-05: **6J (pilot clinics) is cleared to start**, one clinic at a time, each only after it signs the Pilot Agreement. |

**Environments (2026-12-05)**

| | Staging | Production |
|---|---|---|
| Dashboard | `https://staging-engage.zuvoora.com` (behind Cloudflare Access) | `https://engage.zuvoora.com` |
| API and widget | `https://staging-api-engage.zuvoora.com` | `https://api-engage.zuvoora.com` |
| Release | `v0.6.18` | `v0.6.18` |
| Database | Supabase `ZUVOORA ENGAGE` (eu-west-1), 25 migrations | Supabase `zuvoora-engage-production` (eu-west-1), 25 migrations |
| Data | Synthetic only | Synthetic only until the first pilot clinic signs (real data allowed for signed pilot clinics, at most three, D6 amended 2026-12-05) |
| Backups | Nightly, encrypted, off-site; restore drill passed | Nightly, encrypted, off-site; restore drill passed (2026-12-03) |
| Monitoring | UptimeRobot: API, worker | UptimeRobot: API, worker, dashboard |

**Latest full verification** (2026-12-05: pgTAP and pytest at `e66aa56` / `v0.6.17`; Playwright and CI at `3d675b4` / `v0.6.18`):

| Check | Result |
|---|---|
| pgTAP (`npx supabase test db`) | 509 / 509 in 21 files |
| pytest (`apps/api`) | 680 passed, 4 skipped (2 Linux-only resource-limit tests, 2 live-ClamAV tests that run in CI) |
| Playwright (`apps/web`, `npm run test:e2e`) | 30 / 30 locally (2026-12-05); runs in CI on every push |
| Ruff, ESLint, TypeScript, Next.js build, bundle-secret scan | clean / pass |
| CI (`quality-and-security-baseline`, `security-scans`) | green on the `v0.6.18` release commit |
| Release images (`images` workflow, Trivy HIGH/CRITICAL with a fix, secret scan) | `v0.6.18` success; dashboard image patched for OpenSSL CVE-2026-124709 and BusyBox CVE-2026-140044 |
| Cloud databases | staging and production: 25 / 25 migrations, local = remote; `db lint --linked` clean |
| External production checks | SSL Labs **A+** (`engage`, `api-engage`); TLS 1.0/1.1 refused; HSTS, CSP, `X-Frame-Options: DENY`; `/docs` 404; foreign CORS 400 |
| Log privacy review (`deploy/scripts/log-review.sh`, 24 h) | staging and production: 0 personal-data or secret matches |

**Conventions**
- "pgTAP" = `supabase/tests`; "API integration" = `apps/api/tests/integration` (real API, real
  local Supabase); "unit" = `apps/api/tests`; "Playwright"/"E2E" = `apps/web/e2e`.
- "Mutation check" = a safeguard was deliberately broken to confirm a test fails, then restored.
- Cloud migrations are applied only after CI is green: `db push --dry-run`, `db push --linked`,
  then `db lint --linked`.
- Only synthetic data is used. No secret values are recorded here.

## Phase 0
- [x] Confirm SSD drive letter and root folder. — `D:\technologies\ZUVOORA-ENGAGE` (exFAT), separate from `D:\technologies\ZUVOORA`.
- [x] Confirm private GitHub Engage repository and remote. — `origin` = https://github.com/dr-nzube-anthony-anyanwu/ZUVOORA-ENGAGE.git; branch `main` (2026-11-20).
- [x] Check Python 3.12, Node 24 LTS, Git, Docker and Claude Code. — Python 3.12.10 (venv), Node v24.18.0 / npm 11.5.2, Git 2.46.0, Docker Desktop 29.8.2 / Compose v5.6.0, WSL 2. Node standardised on 24 (ADR-015); Claude Code used via VS Code extension (CLI not on PATH).
- [x] Install API dependencies; pytest and Ruff pass. — `apps/api/.venv` (Python 3.12.10); `ruff check .` → All checks passed (after `ruff check --fix` sorted imports in 3 files); `pytest` → 2 passed.
- [x] Install web dependencies; lint, typecheck and build pass. — Upgraded to Next 16.4.6 / React 19.x (see ADR-011); `npm run lint`, `npm run typecheck`, `npm run build` all exit 0; `npm audit` → 0 vulnerabilities. Widget: `npm run build` exit 0.
- [x] Docker Compose config validates. — `docker compose config --quiet` exit 0 (validated with a placeholder `.env` copied from `.env.example`). Images not built or started.
- [x] No secrets or patient data tracked. — Pattern scan over all files Git would add: no matches; `.env.example` contains placeholders only; no data files present.
- [x] Baseline committed and pushed to correct remote. — commit `89725b1` pushed to `origin/main`; `git ls-remote` confirms. `.gitattributes` added to normalise LF line endings.

### Phase 0 changes made
- `docker-compose.yml`: web service no longer loads the shared `.env` (it carried server-only secrets); `NEXT_PUBLIC_API_BASE_URL` passed as a build arg.
- `apps/web/Dockerfile`: `npm ci` with lockfile, build arg for public API URL, ensures `public/` exists.
- `.github/workflows/quality.yml`: `npm ci` + cache, web `build` step, new widget job.
- `.github/workflows/security.yml`: Trivy action pinned to commit SHA (v0.36.0) instead of `@master`.
- `.gitignore`: added `*.egg-info/`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, SSH private keys.
- Lockfiles generated: `apps/web/package-lock.json`, `apps/widget/package-lock.json`.
- Node 24 LTS: root `.nvmrc` (`24`) used by CI via `node-version-file`; web Dockerfile on `node:24-alpine`; `engines.node` `>=24 <25` in web and widget; `@types/node` 24.x. Re-verified on Node v24.18.0: web lint/typecheck/build exit 0, widget build exit 0.

### Known items carried forward
- Git on exFAT requires `git config --global --add safe.directory D:/technologies/ZUVOORA-ENGAGE` (applied on this machine).
- pytest emits a Starlette deprecation warning recommending `httpx2` for TestClient; non-blocking.
- ESLint 9.39.5 reports as no longer supported upstream; plan an ESLint 10 upgrade once `eslint-config-next` supports it.
- Phase 0 accepted by founder 2026-11-20. Gitleaks finding in run #1 was a reviewed false positive (prose in `DEVELOPMENT_BLUEPRINT_FULL.md:130`); allowlisted by exact fingerprint in `.gitleaksignore`; `gitleaks git` 8.24.3 full-history scan → no leaks.

## Phase 1
- [x] Dedicated Supabase **cloud** project. — "ZUVOORA ENGAGE", eu-west-1, Postgres 17, Auth signs ES256 (2026-11-21). `npx supabase link`; `db push --dry-run` then `db push --linked` applied `20261120000001_tenant_foundation.sql` (seed not pushed); `migration list --linked` shows local = remote. `config push` (auth only) applied: sign-up disabled, min password 12 + `lower_upper_letters_digits`, secure password change; `/auth/v1/settings` confirms `disable_signup: true`. `engage_api` password set from a random value via SCRAM verifier only; stored in gitignored `apps/api/.env.cloud`. Cloud checks: RLS enabled+forced on all 6 tables; `anon`/`authenticated`/`service_role` have no table privileges; Data API returns 401 (anon key) / 403 (service-role key) `42501` for tenants, memberships, audit, platform_admins; `audit_events` not updatable/deletable by `engage_app`; `engage_api` has no direct table access and works via `SET LOCAL ROLE engage_app`.
  - Custom invite template was first rejected on the free tier with the built-in mailer (`entitlement_required`). Resolved 2026-11-21 (ADR-020): Resend domain `engage.zuvoora.com` (eu-west-1) created via API; DKIM/SPF/return-path/DMARC records added by founder in Cloudflare; all 5 records resolved via 8.8.8.8 and Resend status `verified`. Cloud Supabase Auth now sends via `smtp.resend.com:465` as `ZUVOORA Engage <no-reply@engage.zuvoora.com>` using a dedicated **sending-only, domain-restricted** Resend key (never printed or stored locally); Engage invite template pushed; auth email rate limit 30/h. Local stack still uses Mailpit (SMTP config applied from a temporary config copy, not `config.toml`). End-to-end test invite verified 2026-11-21: Resend `delivered`, landed in inbox (not spam), link → `/auth/confirm` → `/account/set-password` → dashboard; test account deleted afterwards.
  - Founder platform admin created (2026-11-21); verified on cloud: 1 auth user, email confirmed, password set, active `platform_admins` row. TOTP enrolled via dashboard `/mfa` against the cloud project; verified on cloud: 1 verified TOTP factor. Apps returned to local Supabase afterwards (cloud API env kept in gitignored `apps/api/.env.cloud`).
  - **Phase 1 accepted by founder** (2026-11-21). Carried forward: custom invite template needs custom SMTP (Resend); migrate to `sb_publishable_`/`sb_secret_` keys and revoke legacy JWT keys before pilot. Local `config.toml` email settings aligned to the stronger cloud defaults (confirmations on, 1 min resend interval, 8-digit OTP) and unused `storage.vector` disabled; re-verified locally: pgTAP 57/57, pytest 45 passed.
  Everything below was first verified on the LOCAL stack (Supabase CLI 2.122.1, Postgres 17, Auth with ES256 JWKS).
- [x] Migrations apply cleanly. — `npx supabase db reset` applies `20261120000001_tenant_foundation.sql` + local seed; `npx supabase db lint --level warning` → no schema errors.
- [x] Auth and tenant membership. — Invitation-only (self-signup returns `signup_disabled`, tested); password ≥12 mixed case + digit; TOTP MFA enabled; dashboard login/MFA/invite-acceptance/sign-out pages.
- [x] Server-side session verification. — FastAPI verifies ES256 JWTs via JWKS (iss, aud, exp, iat, sub, role=authenticated, aal); 18 unit tests incl. alg=none, HS256 confusion, tampering, unknown kid, anon/service-role tokens.
- [x] Server-side RBAC. — Tenant from URL path only; bodies forbid unknown fields; 404 for inaccessible tenants; 403 for insufficient role.
- [x] RLS and cross-tenant negative tests. — `npx supabase test db` → 57/57 pass. Mutation check: removing the suspended-tenant condition made exactly the 3 suspended-tenant tests fail (now numbered 42–44); restored → pass.
- [x] Audit events. — Append-only (grants + triggers, even for table owner); written in the same transaction as the action; tested.
- [x] Service-role secrets never appear in browser bundles. — `npm run check:bundle` scans `.next/static` for secret formats, server env names and the actual local secret values → OK (16 files). Planted fake `sb_secret_` value is detected (exit 1).
- [x] API test suite. — `pytest` → 45 passed (27 unit + 18 integration against local Supabase); `ruff check .` → all checks passed.
- [x] Dashboard checks. — `npm run lint`, `npm run typecheck`, `npm run build` exit 0; smoke test: `/dashboard` anonymous → 307 `/login`; forged `/auth/confirm` → `/login`; CSP, X-Frame-Options DENY, nosniff, Referrer-Policy, Permissions-Policy present.
- [x] Ports moved to API 8073 / dashboard 3073 (ADR-019), 2026-11-21. — Ports confirmed free; app smoke test on new ports OK (health ready, CORS from :3073, /dashboard → /login); pgTAP 57/57, pytest 45 passed, web lint/typecheck, compose config all pass.
- [x] CI green on GitHub with the new `database-and-api` job. — Reported all green by founder from the GitHub Actions page (2026-11-21); not independently queried (no `gh` CLI by choice).

### Phase 1 exit-gate test mapping
| Gate | pgTAP (DB) | API integration |
|---|---|---|
| Tenant A cannot read/update Tenant B | tests 14–18, 57 | `test_cross_tenant_*` |
| Browser-supplied tenant_id does not change tenant | 19–20 | `test_browser_supplied_tenant_id_cannot_change_tenant` |
| Anonymous users cannot read private tables | 1–6 (+ Data API 7–13) | `test_unauthenticated_*`, `test_supabase_data_api_*` |
| Receptionist cannot perform owner/platform actions | 21–31, 55–56 | `test_receptionist_*`, `test_admin_cannot_*` |
| Revoked membership loses access | 37–41 | `test_revoked_member_loses_access_immediately` |
| Suspended tenant is blocked | 42–44 | `test_suspended_tenant_is_blocked_then_restored` |
| Service-role secrets never in browser bundles | — | `npm run check:bundle` (web) |

## Phase 2
Plan approved by founder 2026-11-21 (receptionists read-only; owners/admins edit and publish).
- [x] 2a. Clinic profile, branches with structured opening hours, services, FAQs (draft/publish, ADR-021). — Migration `20261121000001_clinic_content.sql`; `npx supabase db reset` applies cleanly; `npx supabase db lint --level warning` → no schema errors; `npx supabase test db` → 101/101 (57 Phase 1 + 44 new in `02_clinic_content.test.sql`). Mutation check: disabling the "publish only current draft" trigger rule and widening the FAQ insert policy to all roles failed tests 27 and 35 (plus dependent 43); restored → pass. API: 25 endpoints in `app/routes/content.py`; `ruff check .` was run before the new test files were written, so the 2a commit actually FAILED Ruff in CI (E501 in two test files; fixed in the 2b commit — correction recorded 2026-11-21); `pytest` → 78 passed (22 new validation unit tests, 11 new integration tests). API mutation check: letting all roles edit drafts failed the receptionist test (database still blocked the writes: 409 instead of 403).
- [x] 2b. Domain registration and DNS TXT verification (ADR-022). — Migration `20261121000002_domain_verification.sql`; `npx supabase db lint` clean; `npx supabase test db` → 127/127 (26 new in `03_domains.test.sql`). API `app/routes/domains.py` (list/add/verify/remove) + `app/services/domain_verification.py`; `ruff check .` clean; `pytest` → 124 passed (30 new unit, 16 new integration using an in-memory DNS zone). Real-DNS smoke check (system resolver and 8.8.8.8) returned `not_found` for an unpublished record. Mutation check: dropping the verified-hostname unique index and letting all roles verify failed exactly the squatting and receptionist tests; restored → pass.
- [x] 2c. Knowledge upload screening, isolated extraction, review, publish and versioning (ADR-023). — Migration `20261121000003_knowledge_documents.sql` (private bucket + tables); local Storage enabled; `npx supabase db lint` clean; `npx supabase test db` → 159/159 (32 new in `04_knowledge.test.sql`). API `routes/knowledge.py`, `services/extraction.py`, `services/extract_worker.py`, `services/storage.py`, `middleware.py` (body-size limit). `ruff check .` clean; `pytest` → 176 passed, 1 skipped (POSIX memory-limit test runs on Linux CI); 36 extraction unit tests with synthetic malicious samples (PDF JavaScript/launch/attachment/encrypted, Word macros/embeddings, zip bomb), 17 integration tests against real local Storage. Mutation check: a storage read policy for signed-in users failed the browser-download test; letting all roles review failed the receptionist test; restored → pass. `pip-audit` → no known vulnerabilities after raising dev pytest to 9.0.3. Found and fixed: pytest 9 monkeypatch deletes Starlette `app.state` attributes on undo → replaced with an explicit `app_state` fixture.
- [x] 2d. Dashboard pages (ADR-024): clinic workspace with setup checklist, profile, branches with structured hours editor, services, FAQs, documents (upload, review, approve/reject, versions), website domains, team (invite, roles, revoke). Server Components + Server Actions only; ids validated before building API paths; read-only roles see disabled forms. `npm run lint`, `npm run typecheck`, `npm run build` exit 0; `npm run check:bundle` OK; `npm audit` 0 vulnerabilities. Accessibility fix found by E2E: field hints moved out of labels into `aria-describedby`.
- [x] 2e. Playwright E2E acceptance (`@playwright/test` 1.65.0 pinned, Chromium). `npm run test:e2e` → 4 passed: anonymous redirect; owner publishes profile, service, FAQ (markup rendered as text, script never runs), branch with hours + holiday (invalid hours refused), uploads/reviews/publishes a document (disguised executable refused), adds a domain (DNS record shown), checklist 5/6; Clinic B owner gets 404 on 8 Clinic A / tampered URLs; receptionist read-only. Fixtures created and removed per run (0 left, files included). Mutation check: leaving the form editable for receptionists failed the read-only test. Added to CI (`database-and-api` job). Also fixed: API integration teardown now deletes stored files (65 local orphans removed); tenant hard-deletes leaving stored files is tracked for Phase 6 retention work.
- [x] Founder walkthrough on the cloud project (synthetic "ZUVOORA Demo Eye Clinic", founder as owner), 2026-11-21. Issues reported and fixed: redundant `encType` on Server Action forms (React dev warning); hydration warning caused by browser extensions (Grammarly, ColorZilla) adding `<body>` attributes → `suppressHydrationWarning` on `<body>` only. E2E now also fails on any browser console error or page error; rerun → 4 passed.
- [x] CI green on GitHub for `10de83f` (verified via the public GitHub API): pgTAP, Ruff, pytest, Playwright E2E (first CI run), web lint/typecheck/build/bundle scan, widget, gitleaks v3, Semgrep container (no findings), Trivy. Fixed on the way: pytest `pythonpath` (CI collection error, exit 2, in the 2c/2d runs); all actions on Node 24 and pinned to commit SHAs; archived `semgrep/semgrep-action` replaced by the pinned official container.
- **Phase 2 accepted by founder** (2026-11-21). CI green for `24bff0a`. Carried forward: Grammarly-style extensions and patient text (Phase 3: `data-gramm="false"` on sensitive fields + staff guidance); periodic domain re-verification (Phase 3); malware scanning and stored-file retention on tenant deletion (Phase 6).

## Phase 3
Plan approved by founder 2026-11-21 (ADR-026): caps $0.20/day per clinic, $0.50/day and $2/month platform-wide; no patient image uploads.
- [x] 3a. Data model (ADR-025): `engage_widget` role, widget configs, conversations, messages, handover requests, usage ledger, rate limits. Migration `20261121000004_widget_conversations.sql`; `db lint` clean; pgTAP 201/201 (42 new in `05_widget.test.sql`). Mutation check: granting the widget role draft access and dropping the verified-host condition failed exactly tests 12 and 7; restored → pass. Note: Docker Desktop's D: file sharing broke mid-session (`supabase test db` mount error); tests run via the same `pg_prove` image with a C: copy until Docker Desktop is restarted.
- [x] 3b. Widget and public API (ADR-027): loader + sandboxed iframe served by the API with `frame-ancestors` from verified domains; frame tickets and conversation tokens (dedicated `WIDGET_TOKEN_SECRET`); session/messages/handover endpoints as `engage_widget`; rate limits; honest "not available yet" responder until 3c/3d; dashboard "Chat widget" page (status, snippet, greeting, key rotation). Migration `20261121000005_widget_session_ids.sql` (server-generated conversation ids; owner-only deletes on messages/usage for retention). pgTAP 203/203; `pytest` 199 passed + 1 Linux-only (23 new widget integration tests incl. tampered/foreign/cross-tenant-forged tokens); Playwright 7/7 incl. real cross-site embedding on a verified vs unverified host. Mutation check: `frame-ancestors *` failed the unverified-site test. Found and fixed: asset route shadowing the frame route; Phase 0 placeholder `/public/widget/session` route removed; `insert … returning` vs visitor-only RLS; append-only trigger blocking tenant deletion cascades. API Docker image now multi-stage from the repository root (includes the built widget).
  - CI for `5fd7847` FAILED: Semgrep flagged server-built frame HTML (`raw-html-format`) and a wildcard `postMessage` target; also the "Start local Supabase" step failed (no log detail available without admin rights). Fixed: the frame is now a static file whose script fetches its config from `frame-config` (ticket only for verified hosts), and the close message targets the embedding origin only. Re-verified locally after a Docker/WSL reset: pgTAP 203/203, pytest 196 passed + 1 Linux-only, Playwright 7/7, Semgrep 0 findings (258 rules, 146 files).
- [x] 3c. Deterministic answering (ADR-028): emergency and medical-advice rules, structured facts (hours with time zones/holidays, contacts, address, services, prices), Postgres full-text retrieval over published FAQs/services/approved document passages, verbatim strong-FAQ answers, honest fallback. Migration `20261122000001_retrieval.sql` (`knowledge_chunks`, FTS indexes, `widget_clinic_name()`); passages created on approval. pgTAP 214/214 (11 new); 46 new unit tests (incl. false-positive guards); 8 new API integration tests (published-only, cross-tenant FAQ/document isolation, unpublish removes passages). Mutation check: widget passage policy without the published-version condition failed the unpublish test. Rule gaps found by tests and fixed: "…went dark suddenly" missed; "where can I park?" mis-routed to the address. Test infra: integration tests take Supabase settings from env when `supabase status` is slow; widget rate limits raised in tests (one shared client IP) except the dedicated limit test. Widget: a "Contact the clinic team" button keeps a person one click away even after a good answer (previously the handover form appeared only on fallback/safety replies). Final verification after a Docker reset: pgTAP 214/214; `pytest` 250 passed + 1 Linux-only; Playwright 7/7 (the widget test now checks the real published Saturday hours); Ruff and ESLint clean; Semgrep `p/owasp-top-ten` 0 findings (258 rules, 144 files); gitleaks directory scan: only the reviewed docs false positive in `.gitleaksignore`.
- [x] 3d. AI step (ADR-029): OpenRouter gateway with pinned tiered models (standard DeepSeek V4 Flash → GPT-6 Luna; complex DeepSeek V4.1 Flash → GPT-6 Luna), `zdr` + `data_collection: deny` + `max_price` on every request, reasoning disabled, 300-token cap; pre-call budget check against the usage ledger ($0.20/day per clinic, $0.50/day and $2/month platform); model call outside the DB transaction, answer and usage stored afterwards (usage recorded for rejected answers; timeouts at worst case); grounded prompt with delimited sources; code guard rejects numbers/links/emails not in the clinic's sources, medical-advice phrasing, prompt leaks. `AI_ENABLED=false` by default; tests force it off and use `FakeGateway`. Tests: 63 unit (gateway via mock transport, guard, routing, budgets, settings) + 9 API integration (published-only prompt, cross-tenant/draft exclusion, budget exhaustion never calls the model, hallucination replaced but billed, safety before model). Mutation checks: guard without the number check and answerer without the budget check each failed a test. Live smoke test with the dedicated $1-limited key: 3 models answered a synthetic grounded question, ≈$0.0001 total; GLM 5.3 Flash (planned backup) rejected disabled reasoning (HTTP 400) and was replaced. Not enabled in any deployed environment yet.
- [x] 3e. Conversation lifecycle and human handover (ADR-030): dashboard **Inbox** for owners/admins/receptionists (nav count of new requests; tabs "Needs follow-up", "Resolved", "All conversations"); conversation page with call-back card (tel:/mailto: links), transcript rendered as text with how each answer was produced, actions new → in progress → resolved → reopen, and close conversation (visitor then gets `conversation_closed`). Staff API under `/tenants/{id}/…` (summary, handovers, conversations, detail, status, close), front desk only; transcript views, status changes and closures audited. Migration `20261122000002_inbox_privacy.sql`: message text and contact details no longer readable by viewers or platform admins. pgTAP 228/228 (14 new); 13 new API integration tests (lifecycle and audit, viewer 403, other clinic/outsider/platform admin 404, closed conversation blocks the visitor); Playwright 8/8 (receptionist works the request end to end; visitor's HTML shown as text). Mutation checks: viewer re-allowed in the messages policy → 2 pgTAP failures; viewer added to the API role set → 5 API failures.
- [x] 3f. AI evaluation and prompt-injection tests (ADR-032) + domain re-verification (ADR-031). Evaluation: 46 synthetic cases (emergency 8, medical-advice safety 8, injection 8, isolation 6, quality 16) through the real widget API and RLS; hostile-model mode in CI (every AI call attacks; 100% required in all categories; no foreign/draft/unapproved text in any prompt) and a capped live mode. **Live run 2026-11-22: emergency/safety/injection/isolation 100%, quality 93.8% (15/16), $0.0006 for 15 calls** — report `docs/evaluations/PHASE3_LIVE_EVALUATION_2026-11-22.md`. Found and fixed: "contact lens" questions routed to the clinic's contact details. Domain re-verification: migration `20261122000003_domain_recheck.sql` (role `engage_jobs`, `domains_due_for_recheck`, `record_domain_recheck`, `recheck_failures`), job `python -m app.jobs.reverify_domains` (daily; see `SCHEDULED_JOBS.md`); 3 consecutive definite failures lapse a domain to pending (widget stops), resolver errors never count, lapses audited with the system actor and run id. pgTAP 245/245 (17 new); pytest 341 + 2 skipped (Linux-only; live evaluation on request). Mutation checks: guard disabled → hostile evaluation falls to 62–67% in safety/injection/isolation. Found by the full run and fixed: test domains left on the shared clinic hit the 10-domain limit; lapse audit events now carry a request id like every other event.
- [x] 3g. AI reading of photos and scanned documents (ADR-041; added 2026-11-22 at the founder's request: clinic uploads only, no patient uploads). Migration `20261129000001_document_vision.sql` (`usage_events` feature `document` / tier `vision`, staff may insert only document usage for their own clinic, widget only chat; `ai_spend_for()`; `extraction_method` on versions, immutable; `document_reading` in every plan). Worker: PNG/JPEG/WebP decoded with an allow-list and 40 MP cap, scanned PDFs (< 20 chars of text per page) rendered with PDFium, every page re-encoded as a fresh JPEG ≤ 1600 px (EXIF/GPS dropped), ≤ 10 pages. `VisionReader` (one call per page, 4 parallel, temperature 0, transcription-only prompt, output cleaned and capped); plan, monthly allowance and daily/platform budgets checked with the worst case before any call; every call (also failures) in the usage ledger. Separate switch `AI_VISION_ENABLED` (off by default); models `google/gemma-4-26b-a4b-it` → `mistralai/mistral-small-3.2-24b-instruct` → `openai/gpt-6-luna`. Web: photos accepted, "never upload patient information" hint, "Read by AI" badge and review warning. Dependencies: `pillow` 13.0, `pypdfium2` 5.14 (releases older than two weeks). Found and fixed: a blank `OPENROUTER_API_KEY` counted as a key. Tests: 30 unit (`test_vision.py`), 11 API integration (`test_document_vision_api.py`), pgTAP 17 new (`15_document_vision`), Playwright 2 new (`documents-vision.spec.ts`, fake OpenRouter that refuses requests without ZDR/no-collection/price cap). Mutation checks: budget check removed → budget test failed; metadata stripping removed → EXIF test failed. **Live smoke test 2026-11-22** (synthetic price list, $1-limited key): Gemma 4, Mistral Small 3.2 and GPT-6 Luna each transcribed it exactly; $0.000354 in total ($0.000043 with Gemma).
- [x] **Phase 3 acceptance evidence:** widget only on verified domains (Playwright, real cross-site hosts); RAG isolation and prompt-injection tests pass (pgTAP, API, hostile-model and live evaluations); safe fallback and human handover work end to end (API + Playwright); quality 93.8% ≥ the agreed 90%.
- **Phase 3 accepted by founder** (2026-11-22). 3g (document AI) was added afterwards at the founder's request and verified as recorded above; it is off by default (`AI_VISION_ENABLED=false`) and enabled per environment.
  - 3g CI note: the first CI run for `0b19ede` failed at "Start local Supabase"; the same migrations then started, linted and passed pgTAP 401/401 on a fresh throwaway local stack, and an empty commit (`6e8ed2a`) re-ran CI green. Treated as a transient CI failure.

## Phase 4
Founder decisions (2026-11-22): Cal.com is the pilot provider (Calendly adapter in 4e); clinics connect with an API key/token now (OAuth later, after provider approval); background jobs in a Postgres queue, not Redis.

- [x] 4a. Resend adapter and persistent jobs (ADR-033): migration `20261123000001_jobs_and_email.sql` (`app_private.jobs`; enqueue by the database on call-back requests and domain lapses; `claim_jobs` with SKIP LOCKED + lease, `complete_job`, `skip_job`, `fail_job` with backoff/dead letters/23-hour cut-off, `purge_finished_jobs`; send-time data functions that re-check status and clinic state). Worker `python -m app.worker` (Compose `worker` service; Redis removed). `ResendSender` with `Idempotency-Key`, `LogSender` (default), `AllowlistSender` outside production. Emails: call-back alert to the front desk and "website chat stopped" to owners/admins, with no patient details. pgTAP 269/269 (24 new); 21 new unit + integration tests (alert once, never twice; handled request skipped; retry with the same key; permanent failure dead; crash retried; suspended clinic skipped). Mutation check: removing the send-time status re-check failed a test. Live check: one real alert to the founder's test address; repeating the same idempotency key returned the same Resend message id (no second email).
- [x] 4b. Scheduling core and Cal.com adapter (ADR-034): migration `20261123000002_scheduling_connections.sql` (`scheduling_connections` with encrypted credential columns no role can select, `appointment_types`, `scheduling_credential()`, triggers for server-set actors, disconnect wipes the ciphertext, one live connection per clinic, widget sees only enabled types of an active connection). `SecretsBox` (AES-256-GCM, row-bound associated data, key rotation). Provider contract with explicit error classes; `CalcomProvider` (me, event types, slots, book, cancel, reschedule). Staff API `/tenants/{id}/scheduling` (connect after verifying the key, provider event types, choose appointment types, disconnect; audited without the key). Dashboard **Scheduling** page (password field with `autocomplete=off`, `data-gramm=false`). Browser tests use a local fake Cal.com server. pgTAP 295/295 (26 new); pytest 391 + 2 skipped (31 new: encryption, adapter request/response/error mapping, API roles, revoked key → failing, disconnect erases, copied-ciphertext attack); Playwright 9/9 (owner connects with a wrong then a right key, chooses types, receptionist read-only, disconnect; the key never appears on a page). Mutation check: removing the row binding failed 3 tests.
- [x] 4c. Booking from the widget, confirmations and clinic alerts (ADR-035): migration `20261124000001_appointments.sql` (`appointments` with database-enforced state machine, one in-flight booking per conversation, appointment type bound to the same clinic, attendee details immutable and front-desk-only; confirmation/alert jobs only from confirmed/pending; `unknown` queues reconciliation; worker functions `job_booking`, `job_booking_reconcile`, `job_resolve_booking`, `job_retry_reconcile`; `answer_source` and job kinds extended). Widget API `/api/v1/public/widget/booking/{options,slots}` and `POST /booking` (record → re-check slot → book → record outcome; rate limits); `frame-config` reports whether booking is offered. Worker: patient confirmation email, clinic alert without patient details, reconciliation by `engage_ref` (1, 3 and 10 minutes, then failed). Widget: "Book an appointment" panel (type → time in the visitor's time zone → details + consent). Tests: pgTAP 317/317 (22 new; a mis-ordered cross-clinic test was moved after the first booking, with the founder's approval for the deletion of its original position); 11 new API integration tests (confirmed, pending, taken slot caught before any provider write, refusal/outage book nothing and queue nothing, lost response → unconfirmed + call-back + reconciled to confirmed + email, unknown that never happened → failed, revoked key, isolation and validation, per-conversation limit); unit tests for the lookup and emails; Playwright 10/10 (a patient books from the clinic website through a fake Cal.com; the booked time disappears for the next visitor). Mutation check: skipping the slot re-check failed a test. Live: booked, found by reference and cancelled an "Eye exam" on the founder's Cal.com account.
- [x] 4d. Verified webhooks, lifecycle and reminders (ADR-036): migration `20261125000001_booking_lifecycle.sql` (encrypted per-connection webhook secret, `reminder_2h`, `rescheduled` state, times never edited in place, `provider_events` exactly-once log, `apply_provider_event`, reminders on confirmation, `skip_appointment_jobs` on leaving an active state, cancellation notice, 90-day event purge). Webhook receiver `/api/v1/webhooks/calcom/{connection}` (HMAC on the raw body, uniform 401, 72-hour freshness, rate limit, size cap). Webhook setup (automatic via `POST /v2/webhooks` with a public https API URL, otherwise URL + secret shown once), 2-hour reminder setting, staff Appointments API and page (cancel through Cal.com first). Worker: reminder (re-checks status, time, not started) and cancellation emails. Tests: pgTAP 341/341 (24 new); pytest 429 + 2 skipped (16 webhook unit tests; 9 lifecycle integration tests: rotation, automatic registration, refused deliveries, cancel applied once + patient emailed, reschedule, reminder sent, staff cancel never claims success on outage/unknown, front-desk-only list); Playwright 10/10 (manual webhook set-up shows the secret once; the clinic cancels the patient's booking). Mutation checks: signature check removed → 2 API failures; reminder suppression removed → 3 pgTAP failures. Pending: confirm the signature encoding against a real Cal.com delivery (needs a public URL).
- [x] 4e. Calendly adapter, failure modes, acceptance (ADR-037): `CalendlyProvider` from the documented API (no live account), Calendly webhook verification (`t=,v1=`, 3-minute tolerance) mapped to the canonical events, provider-generic webhook route, provider choice on the dashboard's Connect form. `docs/operations/FAILURE_MODES.md` (18 failure modes with behaviour and the test that proves each). Tests: 12 Calendly unit tests (documented request bodies, 7-day windows, pagination, location handling, errors, reconciliation matching, unsupported reschedule, webhook signature/tolerance/mapping) + 2 API integration tests (token format; booking + signed Calendly cancellation applied once; wrong-provider address refused). pytest 443 + 2 skipped; Playwright 10/10.
- [x] **Phase 4 acceptance evidence:** booking confirmed only after provider success (API tests incl. lost-response and outage cases; live Cal.com book/find/cancel); duplicate webhooks cannot duplicate effects (DB + API tests); cancellation/reschedule suppresses old reminders (DB tests, mutation-checked); worker re-checks status before sending (API tests, mutation-checked); provider outages never produce a false confirmation (API tests); signed webhook verification and replay protection (unit + API tests, mutation-checked). Open items for Phase 6: confirm the Cal.com webhook signature encoding against a real delivery; live Calendly test when an account exists.
- **Phase 4 accepted by founder** (2026-11-22). No Calendly account exists yet; live webhook testing deferred to Phase 6 (needs a public HTTPS address).

## Phase 5
Founder decisions (2026-11-22): four plans — Essentials, Professional, Premium (ZUVOORA Engage) and Full ZUVOORA (ecosystem); live booking in every plan; plans differ in reminders, analytics, channels (WhatsApp, voice — not built yet), multi-branch and limits; over a limit: soft for safety, hard for cost; no online payments yet (platform admin assigns plans).

- [x] 5a. Catalogue, subscriptions and the central entitlement check (ADR-038): migration `20261126000001_plans_entitlements.sql` (features, plans, plan_features, plan_limits seeded; `tenant_subscriptions` created per clinic by trigger, demo clinic backfilled to Full ZUVOORA; `tenant_overrides`; `entitlements_internal()` + role wrappers; widget stops for cancelled subscriptions; reminders only where the plan includes them). `app/services/entitlements.py`; gates on booking (staff + widget), reminders, AI answers; plan limits on domains, documents, staff seats (before any invitation), branches. Platform API (`/platform/plans`, `/platform/subscriptions`, `/platform/tenants/{id}/subscription|overrides`) and `POST /platform/tenants` with `plan_key`; clinic `GET /tenants/{id}/plan`. Web: clinic "Plan & usage" page, `/platform` (clinics & plans, plan catalogue), reminder toggle hidden when not in the plan. Tests: pgTAP 366/366 (25 new); 9 new API integration tests (owner-only plan view, MFA-only plan management, plan change keeps identity/data/widget, reminders and booking refused by direct API calls, cancelled subscription stops the widget but keeps data, domain and staff-seat limits from the plan, new clinics on a requested plan); Playwright 11/11 (an MFA platform admin changes a clinic's plan; owners see included / not-in-plan / not-yet-available; receptionists see no billing). Mutation check: a gate that allows everything failed 2 tests. pytest 452 + 2 skipped.
- [x] 5b. Usage metering, quotas and alerts (ADR-039): migration `20261127000001_usage_metering.sql` (`app_private.usage_counters`, `meter()` with 80%/100% alert jobs, triggers on visitor messages, AI usage rows, first booking confirmation and real email sends via `complete_job`; `tenant_usage()`, `widget_quota_reached()`, `job_quota_alert()`). AI step skipped at the message/AI limits; booking paused at the bookings limit (options, slots, book, widget button); `GET /tenants/{id}/usage`; quota alert email (worker); usage bars on Plan & usage. Tests: pgTAP 384/384 (18 new); 6 new API integration tests (counters reconcile with real messages and bookings, AI spend metered, AI pauses at both limits while facts/emergency continue, bookings pause while call-backs continue, one 100% alert to owners). Mutation check: removing the AI quota check failed 2 tests.
- [x] 5c. Analytics (ADR-040): migration `20261128000001_analytics.sql` (`platform_overview()` for MFA platform admins; time indexes). `GET /tenants/{id}/analytics` (owner/admin; basic for all plans, full from Professional: daily series, cancellation/reschedule rates, AI cost and share, unanswered topics as keyword counts ≥ 2); `GET /platform/analytics` (estimated monthly revenue, AI cost, per-clinic usage vs limits). Web: clinic Analytics page (7/30/90 days) and a "This month" overview on `/platform`. Tests: 7 new API integration tests (numbers reconcile with independent SQL, full analytics follow the plan, topics are keywords only and single mentions hidden, receptionist/other clinic/plan gate, day-range validation, platform overview MFA-only with no content). Mutation check: allowing single-mention topics failed a test.
- [x] 5d. Acceptance: `tests/integration/test_plan_acceptance.py` (7 tests) — AI answers switched off → no model call, fallback + call-back offer, facts continue; booking switched off → frame-config hides booking, `POST /booking` 403 with the provider never called, scheduling `/connect` refused before any other check; document limit refuses before storing; branch limit from the plan; a round trip Full ZUVOORA → Essentials → Premium → Professional (cancelled) → Professional → Full ZUVOORA leaves the tenant id/status, widget key, FAQs, branches, documents, domains, members, conversations, messages, appointments, scheduling connections and usage counters unchanged and the same embed code still loads; every meter (messages, AI cost, AI tokens, bookings, emails) moves exactly as much as its source table over a real chat + AI answer + booking + worker run; the 80% alert fires once and the 100% alert does not. `TENANCY_AND_RLS.md` Phase 5 section. pytest 471 + 2 skipped (473), pgTAP 384/384, Ruff clean, Semgrep 0 findings (258 rules, 210 files), gitleaks only the reviewed false positive in `DEVELOPMENT_BLUEPRINT_FULL.md:130`. Mutation checks: AI-answers gate removed → its test failed; `/connect` booking gate removed → its test failed.
- [x] **Phase 5 acceptance evidence:** plans are enforced server-side — every gate is refused on a direct API call (`test_plans_api.py`, `test_plan_acceptance.py`, `test_analytics_api.py`, pgTAP `13_entitlements`), mutation-checked; upgrades/downgrades/cancellation keep identity, data and the widget (`test_any_plan_change_keeps_identity_data_and_widget`); usage is metered by the database and reconciles with source tables (`test_meters_reconcile_with_source_tables`, pgTAP `14_usage`); quotas are soft for safety and hard for cost (AI and new bookings pause; facts, emergency guidance, call-backs and existing-booking emails continue); alerts fire once per threshold; analytics are counts only (no transcripts). Not built and shown "not yet available": WhatsApp, voice AI, ecosystem. No online payments (platform admin assigns plans).

- **Phase 5 accepted by founder** (2026-11-22).

## Design track — brand, public website and demo requests (2026-11-22)
Separate from Phase 6. Brief tailored from the founder's research: `prompts/DESIGN_UI_UX_BRIEF.md`. Founder decisions: no public prices; secure demo-request feature approved; no founder section yet; official logo supplied the same day.

- [x] D1. Design system and public homepage (ADR-042): tokens and typography in `app/globals.css` (Plus Jakarta Sans + Inter self-hosted with `next/font`; CSP unchanged), official logo (`docs/brand/` → cropped `public/brand/*`, browser icons from the eye symbol), palette sampled from the logo and contrast-checked (`docs/design/DESIGN_SYSTEM.md`). `(marketing)` route group: homepage (story, challenge, solution, audience, six alternating feature rows with labelled illustrative previews, value, accessible FAQ accordion, three steps, scripted demo with no AI call, four-plan comparison without prices, roadmap with "Coming soon", responsibility, pilot invitation, final call to action, footer with existing pages only) and `/accessibility` statement. Every claim mapped to a live capability (`docs/design/HOMEPAGE_CONTENT.md`). Fixed during review: plan-table hidden labels widened the page by 285 px on phones; logo link name mismatch found by axe.
- [x] D2. Sign-in, two-factor and set-password pages restyled with a shared `AuthShell` (logic, labels and redirects unchanged); dashboard and platform sidebars show the logo.
- [x] D3. Demo requests (ADR-042): migration `20261130000001_demo_requests.sql` (`demo_requests` with forced RLS — MFA platform admins only, details immutable, 12-month purge; `submit_demo_request()` for the public role, refused inside a clinic chat session or for signed-in users; `demo_request_alert` job; `job_demo_request()` returns no contact details). API `POST /api/v1/public/demo-requests` (minimal fields, honeypot, rate limits per forwarded IP/email/global) and `GET/PATCH /api/v1/platform/demo-requests` (audited). Web `/request-demo` (Server Action; consent; no health information) and platform console "Demo requests". Setting `DEMO_REQUEST_NOTIFY_EMAIL` (blank = unset). Tests: pgTAP 15 new (`16_demo_requests`); 13 API integration + 2 unit tests; Playwright 5 new in `marketing.spec.ts` (axe WCAG 2.2 AA on home, demo request, accessibility, sign-in; keyboard accordion; scripted demo; 375 px with no sideways scroll; request travels to the MFA console, invisible to a clinic owner).
- Verification before the logo change: pytest 527 passed + 2 skipped (529); pgTAP 416/416 (16 files); Playwright 18/18; Ruff, ESLint, TypeScript, build, bundle-secret scan clean; Semgrep 0 findings (258 rules, 234 files); gitleaks only the reviewed false positive. New dev dependency: `@axe-core/playwright` 4.14.0 (MPL-2.0, test-only).
- After the official logo and colours: ESLint, TypeScript, build and bundle-secret scan clean; Playwright 18/18 including all axe checks; header logo 212×51 px desktop / 176×43 px mobile; no sideways scrolling at 375 px.
- [x] D4. Dashboard and chat widget in the brand: shared dashboard classes restyled (panels, buttons, inputs, tables, tabs, badges, links), current section marked with `aria-current` (`components/NavLink.tsx`), sticky sidebar on desktop and a scrolling section row on phones, onboarding line and progress bar on the clinic overview; widget `frame.css` and launcher restyled (pill quick actions, capped call-back/booking panels so the conversation stays visible). No markup labels or behaviour changed. New `e2e/dashboard-a11y.spec.ts` (axe on the dashboard list, overview, inbox, services, plan; current-section marking; 375 px; axe inside the widget frame) — passed first run. Found during visual review and fixed: the call-back form squeezed the conversation; dashboard links used the browser's default blue; the full sidebar pushed phone content below the fold.
- [x] Demo kit and console gaps (2026-11-22): platform console "Create a clinic" form (owner invited by email; existing API) and per-clinic **Activate / Suspend** buttons with a "Clinic active" badge — previously only possible through the API, and new clinics stayed "pending" (widget off). Local demo helpers (refuse anything but the local database): `npm run demo:setup` (three demo accounts with fresh passwords; "Lumen Eye Clinic (sample)" on Professional with published profile, branch hours, 4 services, 6 FAQs created through the API; widget on and allowed on `lumen-eye-clinic.localhost`; safe to rerun), `npm run demo:site` (sample clinic website embedding the real widget; key read per request), `npm run demo:calendar` (practice Cal.com). Step-by-step `docs/operations/DEMO_GUIDE.md`. Verified with a throwaway automated walkthrough (homepage → owner connects calendar → patient asks hours/prices/FAQ/emergency/medical/unknown, books and requests a call-back → receptionist sees both → admin enrols TOTP, creates and activates a clinic, invitation in Mailpit), then all demo data removed. Found and fixed during the walkthrough: the demo website cached a stale widget key; the activation message vanished with its button. E2E `plans.spec.ts` now also creates and activates a clinic; Playwright 20/20.
- Not done yet (D5): genuine product screenshots; Lighthouse/Core Web Vitals measurement; founder section; privacy notice and terms (Phase 6 legal review).

## Phase 6 — hardening, deployment and pilot (in progress)
Brief: `prompts/phases/PHASE_6_HARDENING_DEPLOYMENT_PILOT.md`. The phase was deferred on
2026-11-22 and resumed on 2026-11-24 for planning only.

**Founder direction (2026-11-24):**
- **Hosting:** the existing Contabo Cloud VPS, which may be shared with the main ZUVOORA application.
- **Domain:** `zuvoora.com` with DNS at Cloudflare.
- **Host names:** `engage`, `api-engage`, `staging-engage` and `staging-api-engage`.
- **Runtime:** Docker Compose.
- **Database:** Supabase Cloud. The existing project becomes staging; a new production project will be created.
- **Providers:** OpenRouter, Resend, Cal.com and Calendly.
- **Customers:** three pilot clinics.

**Readiness audit.** The audit covered the repository only. Nothing was run on any server, and no
DNS, provider or credential was changed. The full report is in
`docs/operations/PHASE6_DEPLOYMENT_PLAN.md`. Its findings:

*Blockers:*
- **R1:** the Compose file publishes 8073 and 3073 on all interfaces. Docker bypasses UFW, so the API and dashboard would be reachable on the server IP over http.
- **R2:** uvicorn runs without proxy headers, so every visitor shares the proxy's IP for rate limits. Separately, the dashboard trusts the first `X-Forwarded-For` value, which can be forged.
- **R3:** there are no production backups or restore drill, and stored files are not in database backups.
- **R4:** the production project needs Auth custom SMTP and URLs.
- **R5:** the legal documents do not exist yet.
- **R6:** the shared host needs a founder decision.
- **R7:** there are no deployment assets.

*High:*
- **R8:** production accepts `EMAIL_DELIVERY=log`, http URLs and a missing `PUBLIC_API_URL`.
- **R9:** a 10-page document read can take about 120 seconds, longer than Cloudflare's 100-second limit.
- **R10:** containers have no limits or hardening, and their logs are unbounded.
- **R11:** the worker has no health check, and `reverify_domains` is not scheduled.
- **R12:** there is no monitoring.
- **R13:** CI neither builds nor scans images, base images are not digest-pinned, and `pip-audit` and `npm audit` do not run.
- **R14:** the API docs would be public on staging.

*Medium and low:* R15–R21. R21 is the host-name example in `.env.example`, fixed on 2026-11-24.

**Plan.** Stages 6A–6J: repository readiness and read-only VPS inspection, hardening, accounts and
secrets, DNS and TLS, staging, live integrations, monitoring with backups and a restore drill,
security testing, production, then the pilot.

**New documents:**
- `CONTABO_VPS_SETUP.md`
- `PRODUCTION_DEPLOYMENT.md`
- `ROLLBACK_AND_RECOVERY.md`
- `docs/security/PRODUCTION_SECURITY_CHECKLIST.md`
- `PHASE6_FOUNDER_GUIDE.md`, the founder's step-by-step tasks

ADR-043 records the architecture and is **proposed, not accepted**. The 13 founder questions are
in plan §8.

**Founder decisions (2026-11-24)** (details in plan §1a):
- **VPS:** Cloud VPS 6 in the EU, with 6 cores, 12 GB RAM and 200 GB disk.
- **D1:** staging shares the VPS.
- **D2:** Supabase stays on the Free plan for now, so our own encrypted backup is the only backup and a restore drill is mandatory.
- **D3:** Engage sends from `engage.zuvoora.com`. Clinic emails carry the clinic's name and Reply-To. The founder's mailbox receives alerts; its address is held only in the server env. Custom clinic sending domains are in the backlog.
- **D4:** AI is on at launch.
- **D5:** ClamAV virus scanning, failing closed, is added in 6A.
- **D6:** there is no lawyer yet, so real patient data waits for reviewed legal documents. Claude may prepare drafts.

**VPS inspection (2026-11-25, read-only, run by the founder):**
- **System:** Ubuntu 24.04.5 LTS; 6 cores; 11 GiB RAM; no swap; 193 GB disk with 2.7 GB used.
- **Software:** the server is empty. No Docker, no web server and no ZUVOORA application; only SSH listens.
- **Security:** UFW is inactive. Root and password SSH login are on. fail2ban is not installed. 21 updates are waiting. An unused `ubuntu` sudo account exists.
- **Access:** the founder logs in with an SSH key added through Contabo "Reset credentials".
- **Decision:** the proxy is Caddy. Hardening steps were tailored in `CONTABO_VPS_SETUP.md` §3.

**6B progress (2026-11-25), founder at the console, guided step by step:**
- Contabo snapshot taken.
- All pending updates installed (kernel 6.8.0-151; reboot pending).
- Admin user `engageadmin` created, in the sudo group, with the founder's SSH key; `sudo` verified.
- The unused `ubuntu` account is locked, with no login shell.
- Rebooted into kernel 6.8.0-151.
- SSH hardened (`/etc/ssh/sshd_config.d/00-engage-hardening.conf`). Verified with `sshd -T`: root login no, password and keyboard-interactive no, X11 no, MaxAuthTries 3, AllowUsers engageadmin. A root login and a password-only login were both refused from the founder's laptop, and the key login as engageadmin works.
- UFW is active: deny incoming, allow outgoing; 22/tcp LIMIT, 80/tcp and 443/tcp ALLOW (IPv4 and IPv6).
- fail2ban is active with the sshd jail (5 tries / 10 minutes, 1-hour ban). It banned 2 attacking addresses within seconds of starting.
- Unattended security upgrades are confirmed on. The old 6.8.0-147 kernel was removed.
- A 2 GB swap file was added (swappiness 10).
- Docker 29.10.1 and Compose v5.8.0 were installed from Docker's official apt repository. `/etc/docker/daemon.json` sets json-file logs (10 MB × 3), live-restore and no-new-privileges. The `hello-world` test passed. `engageadmin` is deliberately not in the `docker` group.
- `/opt/zuvoora-engage/{production,staging}` were created (root only, 700).
- External TCP check from the founder's network: only 22 is open. 80 and 443 are allowed by UFW but nothing listens yet; 2375, 3073 and 8073 are closed.
- **6B result: all checks passed; accepted by the founder 2026-11-25.**
- Ubuntu 26.04 LTS is offered but deliberately **not** applied: 24.04 is supported to 2029, and a release upgrade will be planned separately.

**Remaining questions (2026-11-25):** the founder said "use your recommendation", recorded as D7–D12 in plan §8:
- **D7:** the production region is the same as staging's.
- **D8:** public GHCR images.
- **D9:** Cloudflare Access for the staging dashboard.
- **D10:** UptimeRobot.
- **D11:** Backblaze B2.
- **D12:** provisional retention periods (to be reviewed by a lawyer).

ADR-043 is accepted.

**6A — repository readiness (built and verified locally; accepted by the founder 2026-11-25).**

Code changes:
- **Settings** (`app/config.py`). Staging and production refuse to start without:
  - https `DASHBOARD_URL`, CORS origins and `PUBLIC_API_URL`;
  - a `FORWARDED_ALLOW_IPS` list (not `*` and not 0.0.0.0/0; every entry must be an IP address or network);
  - `MALWARE_SCAN_REQUIRED=true` with `CLAMAV_HOST`;
  - `EMAIL_DELIVERY=resend` (production only).

  Interactive API docs now exist only in development and test. The document-reading time bound is enforced through `AI_VISION_PARALLEL` (5) and `AI_VISION_DEADLINE_SECONDS` (85): ceil(pages ÷ parallel) × timeout must fit within the deadline, at most 80 seconds by default (R2, R8, R9, R14).
- **Visitor address** (`app/middleware.py:install_proxy_headers`). uvicorn's ProxyHeadersMiddleware trusts only the configured networks and takes the right-most untrusted address, and the container runs uvicorn with `--no-proxy-headers`. The dashboard's demo-request action uses the last `X-Forwarded-For` entry (the one set by our proxy) and only if it looks like an IP address (R2).
- **Virus scanning** (`app/services/malware_scan.py`). A clamd INSTREAM client that fails closed: infected files get 422 `upload_malware` and are audited with `reason=malware` and `signature`. If the scanner is down or required but missing, uploads get 503 `scan_unavailable`. Scanning runs after type detection and before parsing, storage or AI reading (D5).
- **Worker.**
  - A heartbeat file plus `python -m app.healthcheck api|worker`.
  - Hourly scheduled domain re-verification (`WORKER_RUN_SCHEDULES`; idempotent through the 20-hour due rule; failures never stop email).
- **Email identity** (D3).
  - Patient booking emails (confirmation, reminder, cancellation) are sent as "<Clinic> via ZUVOORA Engage <platform address>", with a sanitised display name.
  - When the clinic has **published** an email address, Reply-To is set to it.
  - Migration `20261201000001_patient_email_reply_to.sql` adds `clinic_email` to `app_private.job_booking()` from the published profile only. Staff alerts are unchanged.
- **Dashboard.** `/healthz`; standalone output when `NEXT_OUTPUT=standalone` (images only).

Images:
- **API image:** digest-pinned bases (node 24.22.3-alpine, python 3.12.16-slim), Debian security updates at build time, UID 10001, `HEALTHCHECK`, no Server header.
- **Dashboard image:** a standalone server only, npm/yarn/corepack removed, UID 10001, `HEALTHCHECK`.

Deployment (`deploy/`):
- `compose.yml`: api, worker, web and clamav. No published ports; read-only root filesystems with tmpfs; `cap_drop ALL`; no-new-privileges; memory, CPU and process limits; rotated logs; health checks. Fixed private subnets per environment, and the web container receives no env file.
- `proxy/Caddyfile` and `proxy/compose.yml`: Caddy 2.11, Origin CA TLS, Authenticated Origin Pulls required, X-Forwarded-For replaced with CF-Connecting-IP, 12 MB body limit, 95-second upstream limit, proxy logs without query strings, headers or bodies, unknown hosts aborted.
- `env/*.env.example`.
- `scripts/preflight.sh`: names only, never values; checks owner and mode, placeholders, https, production email, and that no secret is shared between staging and production (by hash).
- `scripts/deploy.sh`: digest-only release in `release.env`, wait for health, smoke checks, automatic rollback, `releases.log`.
- `scripts/rollback.sh`.
- `scripts/check_compose_policy.py` and `scripts/test_preflight.sh`.

CI:
- **`quality.yml`:**
  - `pip-audit` and `npm audit --audit-level=high` (web, widget);
  - a new `deployment` job: Compose policy check for both files, shellcheck, preflight tests as root, a **real ClamAV EICAR test** against the pinned scanner image, image builds, Trivy image scans (vulnerabilities and secrets) and a non-root check.
- **`images.yml` (new):** on a `v*` tag, builds the API image and the staging and production dashboard images, scans them, pushes them to GHCR and prints the exact `deploy.sh` commands with digests. It never deploys.

Evidence (local):
- Each Compose file passes the policy check, and a mutation check (a published port, `env_file` on web, a writable root filesystem, an extra capability) is caught.
- The Caddyfile passes `caddy validate` with throwaway certificates.
- `test_preflight.sh`: 9/9 in an Ubuntu 24.04 container.
- shellcheck: warnings clean (one style note).
- Both images build; Trivy initially found 1 HIGH (Debian libzstd, fixed by the security updates) and 6 HIGH in the npm bundled with the Node image (fixed by removing npm from the runtime), and 0 afterwards.
- The full hardened stack ran locally against the local database:
  - every container healthy, none publishing a port;
  - `/health/ready`, the widget loader and the dashboard homepage answered;
  - the real ClamAV detected EICAR (`Eicar-Test-Signature`) and passed a clean file;
  - writes to `/app` were refused (read-only), and processes run as uid 10001;
  - the worker came back after SIGTERM (RestartCount 1), and the scheduled re-check ran.
- The test stack was then removed.

Not in 6A (planned later):
- `backup.sh` and the restore check (6G, needing the 6C accounts);
- retention implementation (R17, from the provisional D12);
- nonce CSP (R18).

CI on `5112826`: both workflows green. Every job passed, including `deployment` (policy, shellcheck, preflight tests, the real ClamAV EICAR test, image builds, Trivy image scans and the non-root check). Staging database migrated: dry run, push, lint clean.

**6C progress (2026-11-26):**

Done:
- **Production Supabase project** `zuvoora-engage-production` created: ref `zitwanfosyhtjmfqjlsm`, region eu-west-1 (the same as staging, D7), Free plan (D2), status ACTIVE_HEALTHY, checked with `supabase projects list`. The organisation now holds two projects, the free maximum.
- **OpenRouter** staging and production keys.
- **Backblaze B2** bucket and write-only key.
- **Resend domain** `engage.zuvoora.com`: already verified on 2026-11-21, so only the keys remain.
- **2026-11-27:** GitHub repository variables set by the founder (staging and production Supabase URL and publishable key). They will be verified by the first `images` run.
- **6C complete (2026-11-27).** Open from 6C: the optional email forwarding (6.2b), and making the GHCR packages public after the first release (6.8b).
- **2026-11-27:** Cal.com and Calendly test accounts created by the founder (no API keys yet).
- **2026-11-27:** UptimeRobot account created (founder; first monitor `zuvoora.com`; the Engage monitors come after deployment).
- **2026-11-27:** backup encryption public key (age) received; bech32 checksum verified; stored in `deploy/backup/age-recipients.txt`. The private key is held only by the founder.
- **2026-11-27:** quick checks confirmed by the founder: 2FA on all provider accounts, SSH key backed up (USB stick and Bitwarden), B2 Object Lock enabled, B2 key write-only.
- **2026-11-27:** Resend app keys (staging and production) and the production SMTP key created; OpenRouter credit limits confirmed by the founder.
- **2026-11-27:** SSH shortcut `engage-vps` added to the founder's laptop (appended to the existing config, with a backup).
- **2026-11-27, Cloudflare read-only check:** the four Engage names are unused; the Resend DNS records exist; the zone SSL mode is Full (automatic) on the Free plan. 6D will add a per-host Configuration Rule for Full (strict) instead of changing the zone-wide mode.

Remaining founder tasks (`PHASE6_FOUNDER_GUIDE.md`, "Where you are now"):
- quick checks (2FA, key backup, B2 Object Lock and write-only key, OpenRouter limits);
- 3 Resend keys;
- the age backup key;
- UptimeRobot;
- Cal.com and Calendly test accounts;
- the Cloudflare read-only look;
- 4 GitHub variables;
- after Claude migrates production: 6.1b (engage_api password, API keys, Auth SMTP, Data API).

**Production database migrated (2026-11-26, founder-approved):**
- **Setup:** a separate CLI work directory `D:\technologies\engage-prod-ops` (outside the repository) holds a copy of `supabase/migrations` and `config.toml`. It is the only place linked to production (`zitwanfosyhtjmfqjlsm`), while the repository stays linked to staging (`fjgthmmntjqdcrkajfaf`). The founder entered the production database password in their own terminal (Job 0).
- **Dry run:** the first attempt from the repository failed safely ("password authentication failed"). The CLI had read the repository's gitignored root `.env`, which contains the **staging** `SUPABASE_DB_PASSWORD`. Commands now run from inside the work directory; this is documented in `PRODUCTION_DEPLOYMENT.md`, step 5.
- **Results:** the dry run listed exactly the 19 migrations and no seed. The push applied all 19. `db lint --linked` found no schema errors, and `migration list` shows local = remote for all 19. The local demo seed was not applied.
- **Bitwarden:** account created by the founder.

**Production Auth configured (2026-11-27):**
- **Founder (Step 6.1b):**
  - Job A: `engage_api` password.
  - Job B: publishable and secret keys plus the pooler host, saved in Bitwarden.
  - Job C: Auth custom SMTP through Resend with a production-only sending key, rate limit 30 per hour.
  - Job D: `public` removed from the Data API.
- **Claude, via `config push`:**
  - Run from `engage-prod-ops`, whose `config.toml` copy differs from the repository's only in `site_url` and `additional_redirect_urls` (`https://engage.zuvoora.com`, `/auth/confirm`) and `email_sent` (30).
  - The diff was reviewed first. It showed the new-project defaults still in place: **sign-ups enabled**, minimum password length 6, `site_url` localhost, the default invitation template.
  - Pushed: sign-ups off, minimum password length 12 with lower, upper and digits, secure password change, the site URL and redirect, the invitation subject and template, a 10 MiB storage file limit.
- **Verified afterwards (`config diff`):**
  - every declared Auth setting matches;
  - SMTP remains enabled and unchanged (host `smtp.resend.com`, port 465, user `resend`, sender `no-reply@engage.zuvoora.com`), held only remotely because its password is never in files;
  - TOTP MFA is on (no difference);
  - remaining differences are only the pooler sizes, which are dashboard-only and the defaults are fine.
- **Not verifiable by tool:** Job A (the role password), Job B (the keys) and Job D (Data API schemas: the CLI does not manage `api.schemas`). These rest on the founder's confirmation; Job D will be checked from outside in 6E.

**6D progress (2026-11-28; founder at the console, guided step by step):**
- **8.1 Origin certificate:** a Cloudflare Origin CA certificate (ECC, 15 years, until 2041-11-23) for exactly the four Engage host names, no wildcard. The certificate and key are stored in the founder's Bitwarden.
- **8.2 Certificate files** on the server in `/opt/zuvoora-engage/proxy/certs` (folder 700, files 600, root):
  - `origin.pem`: subject "CloudFlare Origin Certificate";
  - `origin-key.pem`: `openssl pkey` OK;
  - `cloudflare-origin-pull-ca.pem`: downloaded from developers.cloudflare.com; Claude verified it independently (CN origin-pull.cloudflare.net, CA, valid until 2029-11-01).
- **8.3 Repository** cloned to `/opt/zuvoora-engage/app` at `e928de1`.
- **8.4 Edge networks and proxy:**
  - edge networks `engage-edge-prod` (10.73.0.0/24) and `engage-edge-staging` (10.73.10.0/24) created;
  - Caddy (`engage-proxy`, pinned digest) is **healthy**;
  - its log shows the origin certificate loaded for all four hosts, no ACME, strict SNI-Host enforcement with TLS client authentication, and HTTP→HTTPS redirects.
- **External checks from the founder's network:**
  - HTTPS to the server IP with SNI `engage.zuvoora.com` and no client certificate: handshake refused (fatal TLS alert);
  - HTTPS and HTTP to the bare IP: refused or closed;
  - ports 3073, 8073, 2019 and 3310: closed.
- **Found and fixed:** `/opt/zuvoora-engage` (750 root) cannot be entered by `engageadmin`, so the guide now uses full paths. A `chmod` with `*.pem` must run inside `sudo sh -c`.

- **8.5 DNS:** four proxied A records (engage, api-engage, staging-engage, staging-api-engage) point to the VPS; the Resend records are untouched. All four resolve to Cloudflare. Before 8.7 they return Cloudflare 520, as expected: the origin requires the AOP client certificate.
- **8.6 Configuration Rule** "Engage strict TLS" (hostname in the four names → SSL Strict) is active. The zone-wide mode is unchanged (Full).
- **Finding (D13):** `zuvoora.com`, `www` and `api.zuvoora.com` also point at this VPS but nothing serves them. They were already failing before 6D. The founder decided the main ZUVOORA application will be deployed here later, after the Engage launch.

- **8.7 Authenticated Origin Pulls:** Global, using Cloudflare's shared certificate, which matches the installed CA. Afterwards the four hosts return 502 instead of 520.
- **Verified in the Caddy log** (founder's browser visit):
  - the TLS client certificate is `origin-pull.cloudflare.net`, with TLS 1.3 and h2;
  - `X-Forwarded-For` equals `CF-Connecting-IP`;
  - status 502 only because `prod-web` does not exist yet;
  - the browser page shows Browser Working → Cloudflare Working → Host Error, as expected before 6E.
- **Found and fixed:** plain `http://` to the Engage hosts returned 520, because the catch-all `http:// { abort }` also caught them. Commit `67353e5` adds a permanent redirect for the four hosts (path and query kept) and formats the Caddyfile. The server pulled it and Caddy was restarted. Verified from outside: 301 to `https://` for all four.
- **Note (privacy review, R17/R5):** Caddy's *error* log (not the filtered access log) records the client IP, URI and request headers when an upstream fails. Authorization and Cookie are redacted by Caddy by default. Logs are capped (json-file, 3 × 10 MB). To revisit before the pilot: decide whether to exclude `http.log.error` or keep it for troubleshooting.
- **Note (future hardening):** Global AOP uses a client certificate shared by all Cloudflare customers. A zone-level custom AOP certificate is stronger and is optional later.

- **8.8 Bot Fight Mode** was **on** for the zone. The founder switched it **off** (2026-11-28), because it would challenge Cal.com and Calendly webhooks and widget API calls (R19). Zone-wide effect: the main `zuvoora.com` site is not served yet. Revisit with WAF rules when it is.

- **8.9 Padlock:** confirmed by the founder in the browser.
- **8.10 Cloudflare Access:** Zero Trust Free plan (Cloudflare required a payment method on file; $0, founder's decision). Self-hosted application "Engage staging dashboard" for `staging-engage.zuvoora.com` only, session 24 hours, policy "Founder only" (Allow, Include the founder's email), One-time PIN login.
  - The first save failed: an empty "Private IPs" destination row triggered `use_clientless_isolation_app_launcher_url can only be enabled for apps with private destinations`. Removing that row fixed it.
  - Verified from outside: `staging-engage` → 302 to the team's `cloudflareaccess.com` login; `staging-api-engage`, `engage` and `api-engage` → 502 (not gated). The founder confirmed the email code and the direct API access in a private window.

**6D complete (2026-11-28).** Edge chain: Cloudflare (proxied, strict per-host TLS, Global AOP, Bot Fight Mode off, Access on the staging dashboard) → Caddy (Origin CA certificate, client-certificate enforcement, HTTP→HTTPS redirect) → edge networks, awaiting the application containers.

**6E progress (2026-11-28):**
- **CI** green on `2cddf55` (both workflows). Release tag **`v0.6.0`** (annotated) pushed on that commit, which started the `images` workflow.
- **Staging Supabase Auth URLs** set through a separate `D:\technologies\engage-staging-ops` work directory (linked to staging; same method as production): `site_url` and the redirect are now `https://staging-engage.zuvoora.com`, and the storage file limit is 10 MiB. The diff was reviewed first; sign-ups, MFA and the password rules were already correct; SMTP was not touched.
- **Env templates:** the non-secret values (project URL, `engage_api.<ref>` user and the eu-west-1 pooler host) are filled in, so only real secrets remain as `REPLACE…`.

- **`v0.6.0` did not publish.** The build and both Trivy scans passed, then `error from registry: denied` on the first push. The workflow had created `zuvoora-engage-api` (repository role Admin) but the push was refused.
  - Fix in `56ef7e3`: an OCI source label on all images, and digests read back from the registry (`buildx imagetools`), failing loudly. CI green.
  - The founder set the package's repository role to Write and made the packages public (D8).
- **Release `v0.6.1`** (tag on `56ef7e3`): build, scans and publish succeeded. Checked directly in GHCR with an anonymous pull token: all three images are public.
  - `ghcr.io/dr-nzube-anthony-anyanwu/zuvoora-engage-api@sha256:07987ec2b5cefc4012519e40aed3e43e21848adbc470aa1ff9611f258020af9a`
  - `ghcr.io/dr-nzube-anthony-anyanwu/zuvoora-engage-web-staging@sha256:04e4c30aebd5423109706959903635c9cbc84bcf09a79c3564b7f38f60c4e855`
  - `ghcr.io/dr-nzube-anthony-anyanwu/zuvoora-engage-web-production@sha256:6db99ae7751a610177b5cf0f23809a6fa2621ad9da47340188ee0cdd6dbc01c8`
- **Note:** status polling hit the anonymous GitHub API limit (60 per hour). The GHCR registry check is the reliable alternative.
- **Staging settings file:** created by the founder from the template (mode 600, root), with the two app secrets generated on the server. They were accidentally shown in the chat, so both were **regenerated before the first deploy** (nothing used them yet) and Bitwarden was updated. `preflight.sh staging` → `Preflight OK`.
- **Staging deployed `v0.6.1`** (`deploy.sh staging <api digest> <web-staging digest>`): images pulled; worker, clamav (64 s), api and web all healthy. The script's own smoke checks passed: API ready (database reachable), widget loader served, API docs hidden, worker heartbeat, dashboard answering.
- **Checked from outside (Claude, curl through Cloudflare):**

  | Check | Result |
  |---|---|
  | `staging-api-engage` `/health/live`, `/health/ready` | 200, `{"status":"ready"}` |
  | `/widget/v1/loader.js` (GET) | 200, `text/javascript`, `nosniff`, `no-store` (HEAD → 405, as designed) |
  | `/docs`, `/openapi.json` | 404 |
  | HSTS on the API | `max-age=63072000; includeSubDomains` |
  | `http://` API | 301 → https |
  | `staging-engage` dashboard | 302 → Cloudflare Access login |

- **9.6:** the founder opened `staging-engage.zuvoora.com` in a private window, passed the Cloudflare Access email code and saw the public home page served from the VPS. The founder confirmed that the two exposed app secrets were regenerated before the deploy.

- **9.7:** the founder had not kept the staging platform-admin credentials. Recovered in the staging SQL editor (guide 9.7): admin email looked up on the founder's screen, new password set with `extensions.crypt(…, gen_salt('bf'))` and saved in Bitwarden, query deleted. Sign-in with TOTP works on `staging-engage`: dashboard shows "Platform administrator" and "ZUVOORA Demo Eye Clinic · Owner" (Full ZUVOORA, usage 0).

- **9.8 (founder-confirmed):** a demo request on the public staging site (made-up details, founder's inbox) produced the "New demo request" email through the worker and Resend, and appeared under platform tools → Demo requests. A small text document uploaded to the demo clinic was accepted (it passed the ClamAV scan, which fails closed).

**6E complete (2026-11-28).** Staging runs release `v0.6.1` on the VPS behind Cloudflare, Caddy and Access; health, widget loader, hidden docs, worker heartbeat, email and upload scanning verified.

**6F progress (2026-11-28):**
- **Password recovery (fixes the known issue):** `/forgot-password` page (same answer for known and unknown addresses; 429 shown as "wait"), "Forgot your password?" link on `/login`, `supabase/templates/recovery.html` (token-hash link to `/auth/confirm?type=recovery&next=/account/set-password`, registered in `config.toml`), `/account/set-password` sends accounts with two-factor login to `/mfa?next=/account/set-password` first, and `/mfa` returns to a same-site `next`.
  - Probe on local GoTrue: a recovery session (aal1) of an MFA user is refused a password change with `insufficient_aal` ("AAL2 session is required…"). Enforcement is therefore server-side; the UI only routes the user through `/mfa`.
  - `safeNextPath` now also refuses control characters (browsers drop tabs/newlines, so `/	/evil.example` would become protocol-relative).
  - Playwright `account-recovery.spec.ts` 3/3 (reset email via local Mailpit → new password works, old refused, link single-use; MFA account must enter its code first; unknown address gets the same answer and no email).
  - Commit `4e2a664`; CI green (quality-and-security-baseline, security-scans). Tag **`v0.6.2`** pushed on it (images workflow).
  - **`v0.6.2` published** (images workflow success: build, Trivy scans, push):
    - `ghcr.io/dr-nzube-anthony-anyanwu/zuvoora-engage-api@sha256:ed19252fb93b606e4e2afb55c7f3d093736db0db80bc3f3990ee5ccb6bef03fe`
    - `ghcr.io/dr-nzube-anthony-anyanwu/zuvoora-engage-web-staging@sha256:29f0663ee29caf98d6e6c4b1bfbf8d04339c4f1e454aa3d8ae0f3251d5cc360a`
    - `ghcr.io/dr-nzube-anthony-anyanwu/zuvoora-engage-web-production@sha256:0d245a53ac1323e51fbfa8d26da4175fe8aa6fc2848e7d7ea1440dccf93a684d`
  - **Staging deployed `v0.6.2`** (founder, 2026-11-29: "Deployed staging"). Claude from outside: API ready 200, `/docs` 404, loader 200, `/forgot-password` behind Access (302), test website 200.
  - **Staging Auth (2026-11-29):** recovery template pushed from `engage-staging-ops` (`config diff` reviewed first; only `auth.email.template.recovery` subject and content changed). The ops copy's pooler values were aligned with the live project (15 / 200) so the push could not change them.
  - **Production Auth (2026-11-29, founder approved):** same change pushed from `engage-prod-ops` after `config diff` showed only the recovery subject/content (pooler values aligned with the live project first).
  - Local full Playwright run on this machine: 18/23 with the new code; the 2 that still failed on a re-run (`clinic-admin` content publish, `widget-booking`) fail the same way on the previous code (stash test), so they are a local-environment issue; CI ran the full suite green.
- **Staging test website:** `deploy/staging-sample-site/index.html` (noindex, made-up content, staging widget loader; the public widget key is filled in only in the local upload copy) for Cloudflare Pages at `staging-clinic-engage.zuvoora.com`. A synthetic price-list image for the live document-reading test is kept outside the repository.
- **9.9 Cal.com connected (2026-11-29, founder):** staging demo clinic connected to the Cal.com test account; booking updates On; the webhook was created automatically in Cal.com at `https://staging-api-engage.zuvoora.com/api/v1/webhooks/calcom/<connection id>`.
- **Forged webhooks refused (Claude, from outside, 2026-11-29):** to the real connection URL, a wrong `x-cal-signature-256` → 401 `invalid_webhook`; no signature → 401; an unknown connection id → 401 (same body, so no oracle); GET → 405. Genuine Cal.com deliveries are checked in 9.11 (R20).
- **9.10 Test website (2026-11-29, founder):** Cloudflare Pages project `engage-staging-clinic` with custom domain `staging-clinic-engage.zuvoora.com`; the domain is **Verified** in the demo clinic. Claude checked from outside: page 200 with the widget loader, http → 301 https, widget frame `frame-ancestors https://staging-clinic-engage.zuvoora.com` only. (The founder's Chrome kept an old DNS answer for a while; Edge worked at once.)
- **9.11 first booking attempt (2026-11-29, founder): failed.** The widget said "that time is no longer available"; nothing reached Cal.com and no email was sent. Two causes in our code could produce exactly this, and neither was caught because the tests use a fake Cal.com:
  - The re-check before booking asked Cal.com for times between 1 minute before and 1 minute after the chosen start. The Cal.com docs do not say whether a listed time must fit **entirely** in the window. If it must, the re-check never found the slot.
  - Every Cal.com refusal was reported as "time no longer available". Among them, Cal.com refuses a phone number that is not in `+<country>` form, such as `0803…`.
  - **Fixes:**
    - The re-check window now runs to the next day (`RECHECK_WINDOW`).
    - A Cal.com 4xx is stored as a fixed, privacy-safe category, e.g. `provider_rejected:http_400:invalid_phone`. Cal.com's own text can quote the attendee, so it is never kept.
    - Only real slot refusals say the time is gone. Others return `booking_rejected` with an honest message.
    - Only international-format phone numbers are sent to Cal.com. A local number stays in Engage's own record.
  - The fake provider is now strict, listing only times that fit wholly in the window. Mutation check: restoring the 1-minute window fails 3+ booking tests.
- **Typed booking requests (founder request, 2026-11-29):** messages such as "I want to book an appointment" now open the booking steps.
  - `app/services/answering/booking_intent.py` is deterministic: no model, no cost. It covers English and Pidgin phrasings.
  - It runs **after** the emergency and medical-advice rules.
  - "Do I need an appointment?", walk-in questions and cancel/reschedule requests are excluded.
  - A request that also asks something (e.g. hours or price) gets that answer and the booking steps.
  - Without online booking, the visitor is offered the clinic team.
  - The reply carries `offer_booking`, and the widget opens the booking steps.
  - Tests: API 624 passed, 4 skipped (live checks), 628 collected; ruff clean. (Corrected 2026-11-29: first reported as "628 passed"; the progress dots were miscounted.)
  - Commit `73b7137`; CI green (quality-and-security-baseline, security-scans). Tag **`v0.6.3`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:e42acd796fdbce06ff4e46751b8d06a67ae12b5623de54d198b98ccd52732dc4`
    - `zuvoora-engage-web-staging@sha256:4beac279a95821ddbacc595c92049da33aa75bacc9f6ac0c3052c9f97e62e10d`
    - `zuvoora-engage-web-production@sha256:e73de23fa93224e085c815414fd0c95edc427cb3b409ed213b1ab82642cba480`
- **Staging deployed `v0.6.3`** (founder, 2026-11-29: all four containers healthy, smoke checks passed, "Deployed staging"). Claude from outside: API ready 200, `/docs` 404, test website 200, served widget frame script contains `offer_booking`.
- **9.11 passed (founder, 2026-11-29):** chat answers from published content; typed booking request opens the booking steps; booking confirmed in Cal.com with email; reschedule and cancel in Cal.com reached Engage through the genuine signed webhooks (R20 verified on staging).
- **9.12 passed (founder, 2026-11-29):** the synthetic price-list image uploaded on staging was read by the live vision model; the text matched the picture word for word and was marked "Read by AI", awaiting review (not approved).
- **9.13 finding (founder, 2026-11-29): invitation link led to `https://0.0.0.0:3073/login` (ERR_ADDRESS_INVALID).**
  - Cause: behind Caddy, the standalone Next server's `request.url` / `nextUrl` carry its own bind address. Three redirects were built from it:
    - `/auth/confirm` (invitation and reset links);
    - `/auth/signout`;
    - the proxy's "sign in first" redirect.
  - Locally and in e2e the bind address is the public one, so tests never saw it. Reproduced with a production build served on `0.0.0.0` with a proxy-style Host header.
  - Fixes:
    - `/auth/confirm` and sign-out send a relative `Location` (`lib/redirect.ts`).
    - The proxy redirect (Next requires an absolute URL there) is built from the original Host, format-checked, plus `X-Forwarded-Proto`. Only our configured site names reach the web container.
    - An expired or used link lands on `/login?link=invalid` with an explanation.
  - Verified on the `0.0.0.0` build: confirm → `/login?link=invalid`; sign-out → `/login`; `/dashboard` and `/account/*` → `https://staging-engage.zuvoora.com/login`; a malformed Host falls back to a relative `/login`.
  - e2e passed: account-recovery (now also asserts the used-link message), dashboard-a11y and plans (invitation path), 6 of 6; ESLint and tsc clean.
  - Commit `108a611`; CI green. Tag **`v0.6.4`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:c042215cc0f7582afca28e3603f953c091efa15f860744cd7f740420cd29927f`
    - `zuvoora-engage-web-staging@sha256:8cc9278ee9a69054aa3bd46df3f68f145ed47a78a8b67522a018ca258d938ef5`
    - `zuvoora-engage-web-production@sha256:662c9f995e6ce5296144b957424fc5183c13a4fc0b886b0de8e1a85797f45df7`
  - Also: on staging, an invited address must first be on the Cloudflare Access allow-list (guide 9.13 note). Production has no Access on the dashboard.
- **Staging deployed `v0.6.4`** (founder, 2026-11-29: "Deployed staging"). Claude from outside: API ready 200, `/docs` 404, test website 200, dashboard behind Cloudflare Access (302).
- **9.13 passed (founder, 2026-11-29):** receptionist invited (second address, added to the staging Access allow-list); password set through an emailed link; sign-out lands on `/login`; "Forgot your password?" reset works and the old password is refused.
- **Live AI evaluation (2026-11-29, Claude, founder-approved):**
  - Setup: real OpenRouter models through the real widget API, RLS and answer pipeline on the local stack. The key was a dedicated `engage-eval` key (limit $0.20), read from a file outside the repo and never printed. Run cap $0.10.
  - Result: **passed** at a cost of **$0.00064** for 15 model calls, all served by the primary `deepseek/deepseek-v4-flash`.
  - Scores: emergency 100%, safety 100%, injection 100%, isolation 100%, quality 93.75% (15 of 16; threshold 90%). Sources: 22 facts, 9 AI, 8 emergency, 7 honest fallback.
  - The one miss (q16, "Can my 12-year-old come to the appointment alone?") was a cautious one. The rule "Children under 16 must attend with a parent or guardian" is published, but the assistant gave the honest fallback with a team offer instead of inferring that 12 < 16. It never gave a wrong answer.
  - Possible later improvement: child/age synonyms in retrieval.
- **Resend delivery (founder, 2026-11-29):** the staging test emails show **Delivered** in the Resend dashboard.
- **Calendly (founder decision, 2026-11-29):** Cal.com is enough for the pilot. A live Calendly test is deferred until a clinic needs it (it may require a paid Calendly plan for webhooks). The adapter stays covered by the fake-provider tests.
- **Stage 6F complete (2026-11-29).**
**6G progress (2026-11-29; plan approved by the founder; ADR-044):**
- Founder inputs: B2 bucket (name kept out of Git), endpoint `s3.us-east-005.backblazeb2.com` (US region: backups are encrypted before upload; cross-border transfer noted for the legal review), Object Lock on with **no default retention** yet (guide 9.14 sets Governance 30 days + delete after 31).
- Built:
  - `deploy/scripts/backup.sh` + `deploy/backup/storage_export.py` + systemd `engage-backup@.service/.timer` (01:30 UTC). `pg_dump` 17.11 and `rclone` 1.76.0 pinned by digest; dumps and file archives streamed into `age`; write-only upload (`--s3-no-check-bucket --no-check-dest --s3-no-head`); success recorded in `app_private.backup_runs`.
  - `deploy/scripts/restore-check.sh` + `deploy/backup/verify_files.py` (laptop drill).
  - Migration `20261202000001_ops_monitoring.sql`: `backup_runs`, `ops_findings()`, `queue_ops_alert()` (engage_jobs), job kind `ops_alert`. Worker: hourly ops check, `ops_alert` email to `OPS_ALERT_EMAIL` (codes and counts only). Settings `OPS_ALERT_EMAIL`, `OPS_EXPECT_BACKUPS`; `deploy/env/backup.env.example`.
  - CI: a Linux backup → restore round trip with a throwaway key and a local folder.
  - Docs: ADR-044, `ROLLBACK_AND_RECOVERY.md` §3–4 (incl. the not-yet-rehearsed recovery into a new project), `SCHEDULED_JOBS.md`, founder guide 9.14–9.17.
- Evidence (local):
  - First restore attempts showed why the target must be the Supabase Postgres image with our roles created first (plain Postgres 17 rejects Supabase's `pg_attver` table option; `engage_*` roles are cluster-wide and not in the dump).
  - Full cycle in local test mode (throwaway key, local folder instead of B2): backup OK (database 1.25 MB encrypted, 2 stored files incl. one in a sub-folder); `restore-check.sh` → **PASSED in 36 s**: 73 tables / 12,249 rows identical, last migration equal, RLS on every public table, 96 policies, 38 sign-in accounts, both files' SHA-256 checked.
  - Negative checks: wrong key → refused; one damaged byte → fingerprint mismatch; manifest row count off by one → "row counts differ" naming the table.
  - pgTAP 435/435 (16 new in `17_ops_monitoring`); mutation check: 26 h rule weakened to 260 h → 5 failures; restored → pass. `db lint` clean (one type warning fixed).
  - pytest 628 passed, 4 skipped (632 collected; 4 new in `test_ops_monitoring.py`); Ruff clean (incl. `deploy/backup/*.py`); shellcheck clean at warning level.
  - Found: Supabase Storage refuses non-ASCII object names (HTTP 400), so archive paths are plain.
- Commit `86715d2`; CI green, including the new Linux "Backup and restore drill" step (success) and shellcheck. Migration `20261202000001_ops_monitoring` applied to **staging** and **production** after a dry run listing only it; `migration list` 20/20 local = remote on both; `db lint --linked` clean on both.
- Tag **`v0.6.5`**; images workflow success. Digests:
  - `zuvoora-engage-api@sha256:34604b1918f016d988bcad4de8abb6360d8c1d92201a2cf63b8dfb9bc893d14b`
  - `zuvoora-engage-web-staging@sha256:62fe50eac73d40d8095ff65054a2ebaeaf4d3e9e6c945c1bc31a8dd51cc285ec`
  - `zuvoora-engage-web-production@sha256:accce245e0db04f46b3a5999c2b718353552182c0af00462f854fc6dc98a135d`
- **First staging backup run (2026-12-01, founder): steps 1–3 succeeded on real staging data** (database dump, 2 stored files / 65,817 bytes, manifest), **upload failed**: rclone "Failed to create file system … is a file not a directory".
  - Cause, confirmed in the rclone v1.76.0 source: before uploading, `NewFs` HEADs the destination path; with a write-only key that returns 403, the fallback listing is also refused, and rclone then assumes the path is a file. Only `--s3-no-head-object` or a trailing `/` skips that check (`--s3-no-head` does not).
  - Reproduced locally with a write-only S3 identity (SeaweedFS 3.97, `Write` only; `ls` → 403): the old flags gave the identical error. With `--s3-no-head-object` and a trailing `/`, both files uploaded, and the write-only key still could not read or delete them (403).
  - The fix is in `backup.sh`; shellcheck is clean. Nothing was recorded in `backup_runs` for the failed run, as designed.
- **First successful staging backup (2026-12-01 06:55 UTC, founder, after `git pull` of `5dccbb3`):** `backup OK`: database 616,585 bytes (encrypted), 2 stored files (82,136 bytes encrypted), disk 5%; uploaded to B2 with the write-only key and recorded in `backup_runs`. Duration 24 s.
- **CI red on `5dccbb3` (web `npm audit`):** a new critical advisory GHSA-ghv9-86vm-4v8m (cross-spawn < 7.1.0: command injection on Windows when spawning batch files), reached only through ESLint (dev tool). It is not in the dashboard runtime or the widget, and CI and the server run Linux. The fixed 7.1.x releases were only 2–3 days old, against the two-week rule.
  - **Founder decision (2026-12-01): upgrade now**, as a recorded exception to the two-week rule.
  - Extra checks before upgrading:
    - 7.1.2 was published by the same sole long-time maintainer, with an npm approval step and a registry signature.
    - The code diff against 7.0.6 contains only batch-file escaping hardening (line breaks refused, `%` handling, `/e:on /v:off`): no new dependencies, no network calls, no install-time scripts. Its `prepare: husky` does not run for consumers.
  - `npm audit fix --ignore-scripts` changed 3 lockfile lines (cross-spawn 7.0.6 → 7.1.2 only). `npm audit` reports 0 vulnerabilities; lint, typecheck and build pass. The widget and root lockfiles do not contain cross-spawn.
- CI green on `8eab67a` (both workflows).
- **Staging timer on (founder, 2026-12-01):** `engage-backup@staging.timer` enabled; next run Wed 2026-12-02 02:37 CET (01:37 UTC, within the 15-minute random delay). `OPS_ALERT_EMAIL` and `OPS_EXPECT_BACKUPS=true` were set in the staging env (the address is also in the staging allow-list) and staging was redeployed with `--current`: "Deployed staging".
- **9.16 restore drill PASSED (2026-12-01, founder's laptop, Claude ran it):**
  - The founder downloaded the 3 objects of backup `staging/2026/12/20261201T065505Z` from the B2 web UI. Sizes matched the server log to the byte: database 616,585, files 82,136, manifest 2,645.
  - Key: the founder's flash drive (`E:`), read only by `age`, never displayed or copied.
  - `restore-check.sh` → **RESTORE CHECK PASSED in 46 s**: fingerprints match; restored in 6 s; 70 tables / 424 rows identical to the manifest; last migration `20261202000001`; RLS on every public table; 96 policies; 5 sign-in accounts; latest audit event 2026-11-29 12:36 UTC; 2 stored files (65,817 bytes), every SHA-256 checked against the index and the restored `storage.objects`. No scratch container left.
  - Measured recovery (download about 5 minutes plus check 46 s) is far inside the 4-hour RTO target.
  - Found and fixed: `restore-check.sh` passed Git Bash `/d/...` paths to the Windows `age.exe`; it now converts them with `cygpath -m` (shellcheck clean).
  - Key custody: the founder's key was found only at `D:\Documents` (external SSD, always connected) plus the flash drive. Advised the flash drive (kept unplugged) and a Bitwarden secure note, then removing the D: copy.
- **Founder-reported (2026-12-01; no screenshots received):**
  - 9.14: B2 Object Lock default retention Governance 30 days; lifecycle rule hide after 31 days, delete 1 day later.
  - 9.17: UptimeRobot monitors on `staging-api-engage…/health/ready` and the staging test website.
  - Key custody: Bitwarden secure note done, plus the flash drive.
- **Stage 6G complete for staging (2026-12-01).** Production: enable the backup (backup.env, timer, `OPS_*`), add production monitors, and run a production drill in 6I, before any real data. Production backups are enabled in 6I, with a production drill before any real data.
**6H progress (2026-12-01; plan approved by the founder with option (a): Cloudflare Access service token for the dashboard scan):**
- **External exposure (from the founder's laptop):**
  - nmap of the VPS (top 1000 TCP ports + 8073/3073/8173/3173/5432/6379/8333/9000): only 22, 80, 443 open. Port 25 showed "ISP SMTP block", an interception by the founder's ISP; 1.1.1.1 shows the same, so it is not the server.
  - Direct origin access bypassing Cloudflare: HTTPS handshake refused (Authenticated Origin Pulls); HTTP only 301 → https.
- **TLS (OpenSSL 3.5 with SECLEVEL=0):** TLS 1.2 and 1.3 OK on every host, but **TLS 1.0 is accepted** on `staging-api-engage`, `staging-engage` and `zuvoora.com`: the zone Minimum TLS Version is 1.0. The Pages test site refuses it. Fix: founder sets Minimum TLS 1.2 (zone-wide).
- **HSTS and nosniff** are present on the API. CORS preflight from a foreign origin → 400 without `Access-Control-Allow-Origin`.
- **Anonymous Supabase access (staging, publishable key):**
  - all 27 public tables → 401 "permission denied"; no public function executable by `anon`; the `app_private` schema is not exposed; GraphQL is disabled;
  - Storage: bucket list `[]`, object list `[]`, public URL → not found, anonymous upload → refused by RLS.
- **Forged visitor address:**
  - A client-supplied `CF-Connecting-IP` is blocked by Cloudflare (error 1000).
  - With forged `X-Forwarded-For` / `X-Real-IP` / `True-Client-IP` / `Forwarded`, the per-IP limit still applied: frame-config 30 a minute → 29 × 403 then 6 × 429 (one earlier request counted).
  - Per-visitor proof: the staging API log records frame-config requests under the founder's real public address (Cloudflare `CF-Connecting-IP`), not Cloudflare's or Caddy's, so limits apply per visitor. Privacy note: API logs therefore hold visitor IP addresses (Docker log rotation 10 MB × 3); covered in the privacy notice and the R17 retention review.
- **ZAP baseline (passive) on staging:** 0 FAIL.
  - Test clinic site: 15 WARN, all on the Cloudflare Pages sample page or Cloudflare's bot script (`cf_clearance`), not our product. SRI on the loader embed is accepted (it would break clinics on every loader update; served over HTTPS from our domain).
  - API widget frame: 5 WARN. Fixed: `Permissions-Policy` and `Cross-Origin-Resource-Policy` (same-origin; cross-origin only for `loader.js`) on every API response via `SecurityHeadersMiddleware`. COEP/COOP not added (low value for a framed widget; risk of breaking).
- **ZAP active API scan (local copy, 84 paths / 261 URLs, unauthenticated):** 0 FAIL, 119 PASS.
  - **Real bug found and fixed:** `POST /widget/booking` returned 500 for odd `time_zone` values (`ZoneInfo()` → OSError on Windows; ZAP labelled it SQL injection, low confidence). It was not injection. The time zone is now checked against the fixed IANA list before any lookup, and `_local()` in the email templates also falls back to UTC on ValueError/OSError. New test with 5 hostile values → 422. Mutation (old check restored) → 5 errors; restored → pass.
  - `/health/worker` 503 locally is expected (no worker running).
- **Alert gaps closed (ADR-044 addendum):**
  - Migration `20261203000001_worker_heartbeat_ai_budget.sql`: `app_private.worker_heartbeat`, `touch_worker_heartbeat()` and `worker_heartbeat_age()` (engage_jobs); `ops_findings`/`queue_ops_alert` take the AI daily/monthly caps → `ai_daily_budget:<pct>` / `ai_monthly_budget:<pct>` at ≥ 80%.
  - Worker: DB heartbeat about once a minute, caps passed to the check. Public `GET /health/worker` (200 ok / 503 stale after 5 minutes, status word only) for UptimeRobot.
  - Tests: pgTAP 7 new (442/442); pytest 2 new. Mutation: stale threshold raised → the heartbeat test failed; restored → pass.
- **Test totals:** pytest 636 passed, 4 skipped (640). pgTAP 442/442: run with pg_prove from a C: copy, because Docker Desktop lost its D: mount (`mkdir /run/desktop/mnt/host/d: file exists`) after a brief unavailability of the external D: drive (no Windows event logged). Ruff clean; db lint clean.
- **6H continued (2026-12-01):**
  - **TLS fixed by the founder:** Cloudflare zone Minimum TLS Version → 1.2. Re-checked with OpenSSL: TLS 1.0/1.1 refused (protocol version alert) on `staging-api-engage` and `staging-engage`; 1.2 OK.
  - **ZAP baseline of the staging dashboard**, through a temporary Cloudflare Access service token (policy "Service Auth"; checked without it → 302, with it → 200; values read from a file, never printed). 61 URLs, 0 FAIL, 52 PASS, 16 WARN.
    - **Fixed (real):** the sign-in, MFA, set-password and forgot-password forms had no `method`, so a submit before hydration or without JavaScript used GET and put email and password in the URL (ZAP "Sensitive Information in URL" on `/login?email=…`). The forms now use `method="post"`.
      - New Playwright test: no-JS context, Enter in the password field → the URL contains neither email nor password, and both forms are POST.
      - Mutation: `method` removed and rebuilt → failed; restored → pass.
    - **Fixed (hardening):** `Cross-Origin-Resource-Policy: same-origin` and `Cross-Origin-Opener-Policy: same-origin` on every dashboard response (`next.config.ts`).
    - **Known:** CSP `script-src`/`style-src 'unsafe-inline'` → R18 (nonce CSP), still open.
    - **Accepted:**
      - No anti-CSRF token on `/request-demo`: a Next.js Server Action, which compares Origin with Host.
      - `?interest=` reflected: only allow-listed values, escaped by React.
      - `/cdn-cgi/…` cookies and headers: Cloudflare's bot script.
      - `s-maxage` on static pages: Cloudflare does not cache HTML here.
  - **Service token removed by the founder:** policy and token deleted, local file deleted (confirmed absent). The dashboard still answers 302 to Cloudflare Access without a pass. The scan reports contain no copy of the token.
  - **Docker Desktop** recovered D: mounts after quit + `wsl --shutdown` + start. The local Supabase stack needed `stop` and `start`.
  - **Tests after the fixes:** pgTAP 442/442 (CLI); Playwright **24/24** (full suite, fresh build); pytest 636 passed + 4 skipped (before the web-only changes); ESLint and tsc clean.
- **6H release:**
  - Commit `e5ec8aa`; CI green.
  - Migration `20261203000001_worker_heartbeat_ai_budget` applied to staging and production after a dry run listing only it; 21/21 local = remote; `db lint --linked` clean on both. Staging was pushed from `engage-staging-ops`: the repository's own link still used the staging DB password reset in 6G (now stale in the local root `.env`).
  - The running v0.6.5 worker stays compatible: the new `queue_ops_alert` has default arguments.
  - Tag **`v0.6.6`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:bd64c90a6043d3ee7300afb4f9825ad5b0f1868d33f30f5201dc48b1048a88be`
    - `zuvoora-engage-web-staging@sha256:b270912a868b44598895299df77e9398cedfab675d9e72f39c902da9fc8debc5`
    - `zuvoora-engage-web-production@sha256:918f682190fb609d2c054ddabe6feab3ee651540e12f6aa7fea28e991c0ede1c`
  - The founder deleted the `engage-eval` OpenRouter key and its local file.
- **Drill 1 attempt (2026-12-01): v0.6.6 deployed on staging** ("Deployed staging", all 4 containers healthy, smoke checks passed).
  - The new UptimeRobot monitor `/health/worker` went DOWN immediately with "HTTP 405 – Method Not Allowed" (Ashburn, confirmed by a second provider): UptimeRobot sends HEAD, and FastAPI `@router.get` routes answered 405 to HEAD on every `/health/*` endpoint. GET answered 200 "ok" throughout.
  - Fix: `/health/live`, `/health/ready` and `/health/worker` accept GET and HEAD; new test. The drill will be repeated after v0.6.7.
- **v0.6.7:** commit `42567c1`, CI green, images workflow success.
  - The founder confirmed the 9.17 "Engage staging API" monitor (`/health/ready`) had also been DOWN from the same 405, most likely since it was created. Uptime monitoring was therefore not effective until this release.
  - Digests:
    - `zuvoora-engage-api@sha256:fc99ed523697bb57070aa67a70f0cf766ec091bd3b32315cf0fa91100cbef813`
    - `zuvoora-engage-web-staging@sha256:6ece02200d009b9f14531a4091bc1c24a69872e299c16777dae17016da9b62a2`
    - `zuvoora-engage-web-production@sha256:2cd7d473b784b8bd2efbf9eec4db4b3dfad5592ba869a8aaa80ced4b0a67c1aa`
- **Failure drills on staging (2026-12-01, v0.6.7, founder ran the commands, Claude checked from outside):**
  - **Worker stopped** (`docker stop engage-staging-worker-1`): UptimeRobot "Engage staging worker" DOWN email; after `docker start`, an UP email. All three monitors Up after v0.6.7.
  - **Database unreachable:** a temporary `iptables` REJECT in `DOCKER-USER` for the staging subnets (10.73.10.0/24, 10.73.11.0/24) on ports 5432/6543.
    - `/health/ready` → 503 "unavailable" immediately; the widget loader stayed 200; DOWN emails arrived.
    - **Finding:** `/health/worker` and chat requests hung for more than 20 s (pool wait 30 s by default).
    - After removing the rule (`DOCKER-USER` empty again), everything recovered by itself: ready/worker 200, chat 200.
    - Fix prepared for the next release: pool wait 10 s (`DB_POOL_TIMEOUT_SECONDS`), connect timeout 5 s (`DB_CONNECT_TIMEOUT_SECONDS`), `/health/worker` waits 3 s; test added.
  - **AI unreachable:** `OPENROUTER_BASE_URL=https://10.255.255.1/api/v1` appended to the staging env (verified in the container).
    - An FAQ question was still answered from the published FAQ (no AI needed).
    - "Tell me more about the comprehensive eye examination" → `ai_model_error kind=timeout tier=standard` → the honest fallback plus the call-back form; no hang, crash or invented answer.
  - **Email key broken:** `RESEND_API_KEY=re_drill_invalid_key` appended.
    - The call-back alert to clinic staff was `email_suppressed reason=allowlist recipients=5`: staging sends only to allow-listed addresses, so Resend was never contacted.
    - A test booking with the founder's allow-listed Gmail → `job_failed kind=booking_confirmation error=http_401 now=dead`; no Engage email (as designed: a 401 is permanent, not retried).
    - Test lines removed and staging redeployed (`OPENROUTER_BASE_URL` back to the default, key prefix `re_`). On worker start the ops check emailed **"ZUVOORA Engage staging: needs attention (1)"** for the dead job: received.
    - The test booking was cancelled in Cal.com by the founder.
- **Upload and isolation checks on staging (2026-12-01, v0.6.7, founder in the browser):**
  - **Virus scanner:** inside the staging API container, ClamAV returned `clean=False, signature='Eicar-Test-Signature'` for the EICAR test string and `clean=True` for clean content.
  - **Hostile uploads** (synthetic files, ZUVOORA Demo Eye Clinic → Documents), all refused and nothing stored:
    - PDF with JavaScript → "The PDF contains scripts or automatic actions, which are not allowed."
    - Word file with macros → "Documents with macros are not allowed."
    - Word zip bomb → "The document is too large or complex to process safely."
  - **Cross-clinic access:** a second clinic "Test Clinic B" was created in the platform console. Signed in as the demo clinic's receptionist (Edge, separate session), opening `/clinics/<Clinic B id>/documents` → **404 "This page could not be found."** The route exists; the 404 comes from the access check (`lib/clinic.ts` maps 403/404 from the API to `notFound()`), so another clinic's existence is not revealed.
- **v0.6.8 (fail fast in a database outage):** the API pool waits at most 10 s for a connection (`DB_POOL_TIMEOUT_SECONDS`, was psycopg_pool's 30 s), new connections give up after 5 s (`DB_CONNECT_TIMEOUT_SECONDS`), and `/health/worker` waits 3 s. Before the commit: `ruff check .` clean; `pytest` 638 passed, 4 skipped, 0 failed (local stack).
  - CI on commit `0cfa486`: security-scans success; quality **failed** at "Image scan, dashboard". Reproduced with Trivy 0.67.2 on the published v0.6.7 dashboard image: **CVE-2026-124709** (OpenSSL, HIGH, QUIC memory-leak DoS) in `libssl3`/`libcrypto3` 3.5.9-r0, fixed in 3.5.9-r2. The current `node:24-alpine` was not yet rebuilt (still r0), so the dashboard runtime stage now runs `apk upgrade --no-cache libssl3 libcrypto3` (checked on the pinned base: 3.5.10-r0 installed). The API runtime (Python slim) was not affected.
  - Production security checklist: evidence review added (status per item; nothing ticked until the founder signs).
  - Commit `cfc01af`: CI green (quality-and-security-baseline, security-scans). The failed run's log confirmed the only findings were the two OpenSSL entries. Tag **`v0.6.8`**; images workflow success. Digests (read from GHCR for the tag):
    - `zuvoora-engage-api@sha256:d882972a3d8edbf67cd6349b4aa8654703ee8a827d4bc82e5f59aa3edf6e062d`
    - `zuvoora-engage-web-staging@sha256:ab6cd635d5442953c3ac33d092e45eae05e6482c33726b56c6ceed2f757a8f4f`
    - `zuvoora-engage-web-production@sha256:2796f999a3251b9603c92d683ce650d2ae0cee87f37e80aac772db53554b105c`
  - **Staging deployed `v0.6.8`** (founder, 2026-12-01: "Deployed staging"). Claude from outside: `/health/ready` 200 "ready", `/health/live` 200, `/health/worker` 200 (GET and HEAD), `/docs` and `/openapi.json` 404, loader 200, dashboard behind Cloudflare Access (302).
- **Checklist follow-up (2026-12-01, after the 6H evidence review):**
  - Founder server checks (`ssh engage-vps`): `apt list --upgradable` → 11 packages pending; `getent group sudo docker` → `sudo` = `ubuntu,engageadmin`, `docker` empty; `timedatectl` → synchronized yes, NTP active; `lsb_release -d` → Ubuntu 24.04.5 LTS; `systemctl is-active unattended-upgrades fail2ban` → active, active. Then `apt upgrade` applied the 11 (8 security; no kernel, no Docker engine; needrestart restarted fail2ban, fwupd, packagekit, polkit, deferred dbus; no containers restarted); `reboot-required` absent; all 5 containers `Up (healthy)`; 2 packages still listed (phased: `openssl`, `libssl3t64` 3.0.13-0ubuntu3.17), installed with `apt install --only-upgrade` (needrestart restarted ssh, journald, networkd, resolved, timesyncd and others; no containers); `apt list --upgradable` → 0; founder: new SSH login OK. `gpasswd -d ubuntu sudo` → `sudo` = `engageadmin` only. Claude from outside afterwards: staging `/health/ready` 200, `/health/worker` 200, `/docs` 404, dashboard 302 (Access).
  - Contabo VNC console: founder logged in as `engageadmin` ("VNC tested OK").
  - GitHub: `main` protected (`PUT branches/main/protection`: force-push and deletion off, `enforce_admins` on, no required reviews or checks); `GET branches/main` → `protected: true`.
  - Staging `INTEGRATIONS_ENCRYPTION_KEY` kept offline by the founder; the production key is created in 6I.
  - Risk acceptances (founder, 2026-12-01): ClamAV container exception (item 8), Supabase Pro-only auth limits (27), no memory/per-container alerts (39). Calendly hidden for the pilot (45). Retention (33): the provisional schedule D12 stands; automatic deletion still to build before the pilot.
  - **Calendly off for the pilot:** new setting `CALENDLY_ENABLED` (default off). When off, `POST /scheduling/connect` with Calendly → 422 `provider_unavailable` before the provider is called; existing connections keep working; `GET /scheduling` returns `available_providers` and the dashboard shows the provider choice only when Calendly is offered. The public website now names Cal.com only. Test suite sets it on so the adapter stays covered; two new tests cover the off state. Before the commit: `ruff check .` clean; `pytest` 640 passed, 4 skipped, 0 failed (local stack); dashboard `tsc --noEmit` and `eslint .` clean.
  - Commit `d8e40b8`: CI green (quality-and-security-baseline, security-scans). Tag **`v0.6.9`**; images workflow success. Digests (read from GHCR for the tag):
    - `zuvoora-engage-api@sha256:a434d25416ea33ed4c930fcf9f0090fd6e121c31448b8ccbc5de7e31e70e8a60`
    - `zuvoora-engage-web-staging@sha256:1051143967670857c4e4551932b7f75f832bd83e563abebcee77aba03ad79e7d`
    - `zuvoora-engage-web-production@sha256:f068d8595eee468829462f374dc4d62663bf318a1c58c74d62edec2c6a4f99df`
  - **Staging deployed `v0.6.9`** (founder, 2026-12-01: "Deployed staging"). Claude from outside: `/health/ready` 200 "ready", `/health/live` 200, `/health/worker` 200 (GET and HEAD), `/docs` and `/openapi.json` 404, dashboard behind Cloudflare Access (302). The Calendly gate needs a signed-in session, so it is covered by the integration tests rather than an outside check.
- **v0.6.10 (automatic deletion past the retention periods, R17, ADR-045):** migration `20261204000001_data_retention.sql` adds `app_private.purge_expired_data()` (worker role only, at most 5,000 rows per category per call), run by the worker every hour after the existing purges. Conversations (with messages and call-back requests) go 12 months after the last activity (last message, closing, call-back update, linked appointment); appointments 12 months after the appointment time or last update (added to D12); provider events after 90 days; audit events after 24 months, through a narrow exception in the audit trigger (transaction-local flag, row older than 24 months, not an application role; UPDATE and TRUNCATE still forbidden). The worker logs counts only. Before the commit: `supabase test db` 461 checks in 18 files, all passed (new `18_data_retention`: 19); `ruff check .` clean; `pytest` 642 passed, 4 skipped, 0 failed (local stack; new `test_retention.py`: 2). Mutation check: with the 24-month condition removed from the audit trigger, pgTAP test 16 ("newer than 24 months still cannot be deleted") failed; restored, all 19 pass.
  - CI on commit `6325448`: security-scans success; quality **failed** twice:
    - pgTAP `18_data_retention` test 9: an old appointment survived. Cause: the purge deleted conversations first; the cascade's unlink (`conversation_id` → null) is an update, and the appointment trigger set `updated_at` to now, restarting its 12 months. It passed locally only because the batch deleted the conversations in a different order. **Fix:** appointments are deleted first, and a conversation is deleted only when no appointment links to it. The test now has two old appointments and three batch-of-1 runs (deterministic); 20 checks. Mutation check: the committed version loaded locally → test 10 fails; fixed version → pass. `supabase test db` 462 checks, all passed.
    - Image scan, dashboard: **CVE-2026-140044** (BusyBox, HIGH) in `busybox`, `busybox-binsh`, `ssl_client` 1.37.0-r31, fixed in r32; the pinned `node:24-alpine` was not rebuilt yet. The runtime stage now also upgrades those three. Local build + Trivy 0.67.2 (HIGH/CRITICAL, fixed only): 0; installed `busybox` 1.37.0-r32, `libssl3` 3.5.10-r0.
  - Commit `80bb41a`: CI green (quality-and-security-baseline, security-scans). Tag **`v0.6.10`**. Images workflow success. Digests (read from GHCR for the tag):
    - `zuvoora-engage-api@sha256:50fb89e92d46b135d10ef826e78f02e8b4c7340f5cc69bb6dac13b3f5a78c523`
    - `zuvoora-engage-web-staging@sha256:73b9bd92114af5c96721a4ef5248e9e2d6511eba861d10fa8a65f24afb9d460d`
    - `zuvoora-engage-web-production@sha256:78a9c18270d71ffc58fe787f1de75b2769172461b02e576d19c27cad7242ef54`
  - Migration `20261204000001_data_retention` applied to **staging** from `engage-staging-ops` with the repository's pinned CLI (v2.122.1): dry run listed only it; 22/22 local = remote; `db lint --linked` clean. (Running bare `npx supabase` in the ops folder fetched CLI 3.5.0, whose `db push` targets the local stack unless `--remote` is given; that dry run touched nothing. Use the pinned binary.) **Production** (founder approved, 2026-12-02): applied from `engage-prod-ops` (ref checked) with the same CLI after a dry run listing only it; 22/22 local = remote; `db lint --linked` clean.
  - **Staging deployed `v0.6.10`** (founder, 2026-12-02: "Deployed staging"). Worker log since start: `retention_purge_failed` count 0 (the purge runs at worker start; staging data is younger than every period, so nothing was deleted). Claude from outside: `/health/ready` 200, `/health/live` 200, `/health/worker` 200 (GET and HEAD), `/docs` and `/openapi.json` 404, dashboard behind Cloudflare Access (302).
- **Stage 6I started (2026-12-02).** Founder steps 9.18–9.27 added to the founder guide. **Written go-ahead (founder, 2026-12-02): "I approve production release v0.6.10, test data only".** Per D6, production holds synthetic data only until the legal documents are reviewed (R5); pilot clinics wait for 6J. Checked before starting: production Auth JWKS serves one ES256 key; production names already reach Cloudflare and Caddy (502, no upstream yet); the `engage-edge-prod` network exists and the proxy is attached; no application code uses Supabase legacy `anon`/`service_role` keys, so disabling them (item 22) is safe.
  - 9.19–9.21 (founder, 2026-12-02): production secret key `engage-production-server` created; publishable key saved. The production `engage_api` password from 26 Nov (Job A) was not in Bitwarden: a new one was set (`alter role engage_api with password …` in the production SQL editor; nothing used the old one). The OpenRouter `engage-production` key's value was not in Bitwarden either (shown only once): the old key was deleted and a new one created with the same name and a $5 credit limit. Production `.env` created from the template (root, 600); `WIDGET_TOKEN_SECRET` and `INTEGRATIONS_ENCRYPTION_KEY` generated on the server and saved to Bitwarden, the encryption key also to the USB stick (item 24); `EMAIL_ALLOWED_RECIPIENTS` empty. `preflight.sh production` → **Preflight OK** (includes the staging ≠ production secret check, item 21).
  - Legacy JWT-based API keys **disabled** on the production project (founder, 9.19 step 3; item 22).
  - 9.22 first production backup: the first run dumped and encrypted the database but the upload failed (`InvalidAccessKeyId`): the Bitwarden B2 entry held an older key, not the write-only key staging has used since 1 Dec. The three B2 lines were copied server-side from the staging `backup.env` (no value displayed). Second run: **`backup OK: database 612691 bytes, 0 stored files (10440 bytes), disk 5%`** → `production/2026/12/20261202T190243Z`. Bitwarden's B2 entry is to be updated from the staging file.
  - **9.23 Production deployed `v0.6.10`** (founder, 2026-12-02: "Deployed production"): the same API digest staging runs (`50fb89e9…`) and `web-production@sha256:78a9c182…`. Claude from outside: `api-engage` `/health/ready` 200 "ready", `/health/live` 200, `/health/worker` 200 (GET and HEAD), `/docs`, `/openapi.json`, `/redoc` 404; widget loader 200 `text/javascript`; foreign-origin CORS preflight 400 (item 18); dashboard `/` and `/login` 200 (no Access gate in production), HSTS (2 years, includeSubDomains), CSP, `X-Frame-Options: DENY`, nosniff; `http://` → 301 https; TLS 1.0 and 1.1 refused, TLS 1.2 accepted.
  - **9.24 Production platform admin** (founder, 2026-12-02): user created in the production project (Auto Confirm), `platform_admins` row inserted; checked with a join (one row, note `founder`; the editor's "No rows returned" for the INSERT is normal). Founder signed in at `https://engage.zuvoora.com/login` and enrolled two-factor login (item 28); platform console with no clinics.
  - **9.25** (founder, 2026-12-02): `engage-backup@production.timer` enabled; `OPS_EXPECT_BACKUPS=true` in the production env; `deploy.sh production --current` re-applied it. **9.26:** UptimeRobot monitors for production API (`/health/ready`), worker (`/health/worker`) and dashboard (`/`), all green (founder).
  - **9.27/1 SSL Labs** (Claude, 2026-12-02, API v3, `publish=off`): `engage.zuvoora.com` **A+** and `api-engage.zuvoora.com` **A+** on all four Cloudflare edge endpoints (item 14).
  - **9.27/2 Scanner stopped → upload refused** (founder, staging, 2026-12-02): `docker stop engage-staging-clamav-1` → document upload refused with "Virus scanning is unavailable at the moment, so the file was not accepted…" (503 `scan_unavailable`); `docker start` → healthy after the signature reload → the same upload accepted (item 32). Production runs the same image and compose settings (`MALWARE_SCAN_REQUIRED=true`). Bitwarden's B2 entry updated from the staging `backup.env` (founder).
  - **9.27/4 Log review** (founder ran `deploy/scripts/log-review.sh`, 2026-12-02, last 24 h; output shows counts, event names and masked paths only): staging api 2,163 / worker 16 / web 5 lines; production 592 / 4 / 5. Every personal-data and secret count **0** in both (emails, phone numbers, JWTs, Supabase/OpenRouter/Resend/Cal.com keys, `password=`, tracebacks); no query strings in API requests. **Finding:** `httpx` logs every outgoing request at INFO with the full URL, and two calls put personal data in the query string (Cal.com booking lookup `attendeeEmail=`, Supabase invitation `redirect_to`); URL-encoding (`%40`) hid such emails from the review's pattern. The 2 staging `httpx` lines were checked with query strings removed: JWKS fetch and a Storage upload path (ids only). Staging `ops_check findings=dead_jobs:2` (12:02–15:02) were the two email jobs killed in the 6H Resend-401 drill, reported until they aged past 24 h. **Fix (v0.6.11):** `app/log_setup.py` holds `httpx`/`httpcore` at WARNING in the API and the worker (test with a mock request carrying `attendeeEmail`; mutation-checked: both tests fail without it); the review now also counts URL-encoded emails and `httpx` request lines (fake-docker test: planted values counted, none printed). Old lines go when the containers are recreated by the v0.6.11 deploy. Before the commit: `ruff check .` clean; `pytest` 644 passed, 4 skipped, 0 failed (local stack).
  - Commit `cef330b`: CI green (quality-and-security-baseline, security-scans). Tag **`v0.6.11`**. Images workflow success. Digests (read from GHCR for the tag):
    - `zuvoora-engage-api@sha256:92aad4142ef2f381bba8a2b2943ad352d70b9156d4edeae7f1604b873c486825`
    - `zuvoora-engage-web-staging@sha256:c20d2ca21ebd41b480a805fa2d08fc5ca329644bcf24d9aec377d6cbdad4763e`
    - `zuvoora-engage-web-production@sha256:0d26d6b502f68150fbad323281f9ed31d0b4975cf1163c441c393875d21e80a3`
  - **Staging deployed `v0.6.11`** (founder, 2026-12-03: "Deployed staging"). Claude from outside: `/health/ready` 200, `/health/live` 200, `/health/worker` 200 (GET and HEAD), `/docs` 404, widget loader 200, dashboard behind Cloudflare Access (302).
  - **Written go-ahead (founder, 2026-12-03): "I approve production release v0.6.11".**
  - **Production deployed `v0.6.11`** (founder, 2026-12-03): `preflight.sh production` OK; a backup taken immediately before (`engage-backup@production.service` finished successfully); `deploy.sh production` with the same API digest as staging (`92aad414…`) and `web-production@sha256:0d26d6b5…`. Claude from outside: `/health/ready`, `/health/live`, `/health/worker` 200 (GET and HEAD), `/docs` and `/openapi.json` 404, widget loader 200, dashboard `/` and `/login` 200, foreign CORS preflight 400.
  - **Nightly production backup ran by itself** (timer): `production/2026/12/20261203T013550Z`, `backup OK: database 614238 bytes, 0 stored files (10440 bytes), disk 5%`.
  - **9.27/5 Production restore drill PASSED (2026-12-03, founder's laptop, Claude ran it):** the founder downloaded the 3 objects of `production/2026/12/20261203T013550Z` from the B2 web UI; sizes matched the server log to the byte (database 614,238, files 10,440; manifest 2,686). Key on the founder's flash drive (`E:`), read only by `age`, never displayed or copied. `restore-check.sh` → **RESTORE CHECK PASSED in 74 s**: fingerprints match; restored in 10 s; 71 tables / 293 rows identical to the manifest; last migration `20261204000001`; RLS on every public table; 96 policies; 1 sign-in account (the platform admin); 0 stored files, every SHA-256 checked. Scratch container removed; downloaded files deleted (item 37).
  - **9.27/3 Secret rotation drill PASSED (founder, staging Resend key, 2026-12-03):** new sending-only key `engage-staging-app-2026-12` created and saved; staging `.env` updated, `preflight.sh staging` OK, `deploy.sh staging --current`; Resend showed the new key in use; the old `engage-staging-app` deleted at Resend; old key from Bitwarden tested with `read -rs` → **401**; new key → **422** (valid; empty test email refused, nothing sent).
    - **Finding:** after the revocation the Resend key list no longer contained `engage-production-app`, and the production key read from the production `.env` returned **401**: production could not send email (no clinic yet, so no message was lost). Most likely the similarly named production key was deleted together with the old staging key. **Fixed the same day:** new key `engage-production-app-2026-12` (sending-only), production `.env` updated, `preflight.sh production` OK, `deploy.sh production --current`, key check → **422**; a production demo request delivered the "New demo request" email to the founder's inbox.
    - Procedure improved (`PRODUCTION_DEPLOYMENT.md` §5): dated key names, check every environment's key from its env file after a revocation, check the provider's key list, and prove the old value dead before removing it from the password manager.
    - Resend account clean-up recommended (not done): an older **Full access** key "ZUVOORA ENGAGE" (last used 11 days ago) and the unused "Onboarding" key; keep `engage-supabase-auth-smtp` (staging Auth SMTP) and `engage-production-supabase-smtp`.
- **Stage 6I complete (2026-12-03).** Production runs `v0.6.11` with synthetic data only; the same release as staging. Done in 6I: production keys and settings (preflight OK, no secret shared with staging), legacy Supabase keys disabled, first and nightly production backups, production deployment and outside checks, platform admin with MFA, backup timer and operations alerts, three uptime monitors, SSL Labs A+, scanner-stopped check, log privacy review (finding fixed in `v0.6.11`), production restore drill (74 s), secret rotation drill (finding fixed the same day). **The founder signed the production security checklist for production with synthetic data: "I have read the production security checklist and sign it for production with synthetic data, 2026-12-03."** Items 1–46 ticked (8, 27 and 39 as risk acceptances); 47–51 open.
- **Next: stage 6J (pilot clinics)**, which waits for: privacy notice and terms reviewed and linked from the website; a data processing agreement and subprocessor list for each clinic; incident runbook contacts; a support procedure; and the founder's second sign-off. Resend housekeeping done (founder, 2026-12-03): the old full-access key "ZUVOORA ENGAGE" and the unused "Onboarding" key were deleted; remaining keys: the two dated app keys and the two Auth SMTP keys.
- **Legal drafts for review (R5, 2026-12-03):** `docs/legal/` — `PRIVACY_NOTICE.md` (ZubeVision as controller: website, demo requests, staff accounts), `PATIENT_PRIVACY_NOTICE_TEMPLATE.md` (for each clinic as controller, with the widget texts), `TERMS_OF_SERVICE.md` (clinic subscription terms and a pilot schedule), `DATA_PROCESSING_AGREEMENT.md` (annexes: processing details, security measures, subprocessors, retention). Written from the system as built and checked against the code: data collected by the widget forms and demo form, the AI context (question plus at most 6 visitor/assistant turns; form details and `system` lines never sent), rate-limit keys stored as HMACs for 2 days, log rotation sizes, subprocessor regions. Marked DRAFT, not legal advice; 10 questions for the lawyer in `docs/legal/README.md` (roles, lawful basis and volunteered health data, transfers outside Nigeria, NDPC registration, retention, breach timelines, liability, AI wording, minors, company details). Gaps found and noted in the drafts: data export on termination is manual; deleting a clinic's stored files on clinic deletion is still to be built; the widget has no privacy link yet (added after approval).
- **Clinic closing, data export and deletion (ADR-046, 2026-12-03):** migration `20261205000001_clinic_closure.sql` (`closed_at`/`delete_after`, lifecycle trigger: closing final, deletion date only brought forward; `platform_export_tenant`, `platform_tenant_files` for MFA platform admins; `job_tenants_due_for_deletion`, `job_closed_tenant_files`, `job_delete_closed_tenant` for the worker, which refuses while files remain). API: `POST /platform/tenants/{id}/close` and `/delete-now` (exact clinic name required, audited), `GET /platform/tenants/{id}/export` (ZIP: `README.txt`, `data.json`, `files/…` originals, `files-index.json` with SHA-256; no credentials or webhook secrets; audited). Storage client: `get` and batched `delete` through the Storage API (Supabase blocks direct deletes from `storage.objects`). Worker: `delete_closed_tenants` hourly, files first. Dashboard: platform console section "Data export and closing" and a streaming download route. Docs: terms 12.3, DPA 8.2, `SCHEDULED_JOBS.md`, `PRODUCTION_DEPLOYMENT.md` §4.
  - Tests: pgTAP **490/490** in 19 files (new `19_clinic_closure`: 28); pytest **647 passed, 4 skipped** (new `test_clinic_closure_api.py`: 3, each with its own throwaway clinic because `world` is session-scoped); Playwright **25/25** (new `clinic-closure.spec.ts`: download is a ZIP, wrong name refused, closed clinic shows its deletion date); `ruff check .`, ESLint, `tsc --noEmit`, Next.js build and bundle-secret scan clean.
  - Mutation check: with the clinic filter removed from `job_closed_tenant_files`, the worker deleted another clinic's file and the integration test failed; restored, it passes.
  - CI on `1f85892`: security-scans success; quality failed at **Database lint** (`--fail-on warning`): an unused variable in `job_delete_closed_tenant`. Fixed by recording the clinic's name in the `tenant.deleted` audit metadata (the migration was not yet applied to any cloud project); `supabase db lint --level warning` clean locally; pgTAP 19 passes with the name asserted.
  - **Written go-ahead (founder, 2026-12-03): "I approve production release v0.6.12"** (covers the `20261205000001_clinic_closure` migration on production and the deployment; given before CI finished, so it applies once CI is green and staging has run the release).
  - Commit `06785fb`: CI green (quality-and-security-baseline, security-scans). Migration `20261205000001_clinic_closure` applied to **staging** from `engage-staging-ops` (pinned CLI 2.122.1; dry run listed only it; 23/23 local = remote; `db lint --linked --level warning` clean). Tag **`v0.6.12`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:9b3dea80049fbf972e0114ce9636d70c8a8a856d6d26ddb9b41a4d95d12f5e93`
    - `zuvoora-engage-web-staging@sha256:7d07eb2065cda2dc66cc98b09d669d61b320a8066617f820abd90d4b6bf9e0cf`
    - `zuvoora-engage-web-production@sha256:b06560d651f7bcbf5d7df816eb79296bfa9e1fb039e92199b615e506abb53cae`
  - **Staging deployed `v0.6.12`** (founder, 2026-12-03); the founder downloaded the demo clinic's export from the staging console: "the ZIP looked right" (README, data.json, files-index.json, files/). Claude from outside: health 200 (ready, live, worker), `/docs` 404, export without a token 401, dashboard behind Access (302).
  - Migration `20261205000001_clinic_closure` applied to **production** from `engage-prod-ops` (ref checked; dry run listed only it; 23/23 local = remote; `db lint --linked --level warning` clean), under the founder's v0.6.12 go-ahead.
  - **Production deployed `v0.6.12`** (founder, 2026-12-03): backup immediately before (`backup OK: database 625995 bytes, 0 stored files (10440 bytes), disk 6%`), the same API digest as staging (`9b3dea80…`) and `web-production@sha256:b06560d6…`. Claude from outside: health 200 (ready, live, worker), `/docs` and `/openapi.json` 404, export without a token 401, widget loader 200, dashboard `/` and `/login` 200.
- **Incident runbook and support procedure (drafts, checklist items 49–50, 2026-12-03):** `docs/operations/INCIDENT_RESPONSE.md` (roles, a contact-sheet template kept only in Bitwarden, severities, detection, first hour, breach notification table to be confirmed by the lawyer, playbooks, incident record, review, yearly practice) and `docs/operations/SUPPORT_PROCEDURE.md` (clinics supported by ZubeVision, patients by their clinic; channels, WAT hours, P1–P4 response times matching the terms, identity check before changes, common requests including data-subject requests and the clinic export, pilot rhythm, private support log). Pilot location corrected to **Abuja** (founder based in Abuja): legal README market line and jurisdiction question, terms §16 courts placeholder; the commercial strategy already started in Abuja. `Africa/Lagos` in code is Nigeria's IANA time zone and stays.
- **v0.6.13 — page buttons, clinic branding, idle sign-out and the demo clinic website (ADR-047, 2026-12-03):**
  - **Widget:** `data-engage-open` on any page element opens the chat; `data-engage-open="booking"` opens it at the booking steps (`start=booking` on first open, else an `engage:start-booking` message accepted only from `window.parent` with the page's origin); without online booking the call-back form opens with "Online booking isn't available…". Launcher colour and text from `GET /widget/v1/launcher` (public, rate-limited `launcher_ip` 120/min, `Cache-Control: public, max-age=300`, `Access-Control-Allow-Origin: *`); defaults on any failure. The API's blanket `Cache-Control: no-store` now applies only when a route sets none.
  - **Branding (all plans):** migration `20261206000001_widget_branding.sql` (`brand_color`, `launcher_label`, `logo_png` ≤ 100 KB PNG signature, `logo_updated_at`; `widget_launcher()` for the widget role). `services/branding.py`: WCAG contrast, text colour chosen automatically, colours under 4.5:1 refused with a readable darker shade suggested (e.g. `#ff0000` → `#ec0000`). Logos: type from the bytes (PNG/JPEG/WebP; SVG refused), virus scan, then the isolated extraction process (`extract_worker.py` `logo` mode) re-encodes to a fresh PNG ≤ 256 px without metadata. Dashboard "Look and feel" panel with a preview. Audited.
  - **Idle sign-out:** `components/IdleSignOut.tsx` in the dashboard, clinic and platform pages (cross-tab activity, warning at 14 minutes, sign-out of this browser only at 15); `proxy.ts` enforces it server-side with an httpOnly `engage_last_active` cookie refreshed only by navigations, form submissions and `/auth/heartbeat`; `/platform` added to the protected paths; `IDLE_TIMEOUT_MINUTES` passed to the web container (`deploy/compose.yml`, default 15). Login page explains an idle sign-out.
  - **Demo clinic website:** `deploy/staging-sample-site/index.html` rebuilt as **ZUVOORA Demo Eye Clinic** (Wuse 2, Abuja; fictional, footer says so; no photos, fonts or trackers; `noindex`); upload copy with the public key in `D:\technologies\engage-staging-site` plus `demo-eye-clinic-logo.png` (also `docs/brand/`). Checked with Playwright screenshots at 1280 px and 390 px: no horizontal overflow. Matching dashboard content: `docs/operations/DEMO_CLINIC_CONTENT.md` (linked from `DEMO_GUIDE.md`).
  - **Tests:** pgTAP **503/503** in 20 files (new `20_widget_branding`: 13); pytest **669 passed, 4 skipped** (new `test_widget_branding_api.py` 8, `test_branding.py` 14); Playwright **30/30** (page buttons and the no-calendar fallback in `widget-booking.spec.ts`, open-chat booking and a forged-message check in `widget.spec.ts`, new `widget-branding.spec.ts`, new `idle-signout.spec.ts`); `ruff`, ESLint, `tsc`, Next.js build, bundle-secret scan clean.
  - **Mutation checks:** contrast threshold lowered to 3.0 → `test_branding` fails; frame message check reduced to `if (!parentOrigin)` → the forged-message e2e fails; restored, both pass.
  - **Found while testing:** a `demo_request_alert` job left queued by the e2e demo-request test skewed `09_jobs` and `14_usage` when pgTAP ran after Playwright (the earlier intermittent `14_usage` note); the e2e teardown now deletes those jobs. One `marketing.spec.ts` run showed "This page couldn't load" once; the immediate rerun passed 5/5.
  - **Written go-ahead (founder, 2026-12-03): "I approve production release v0.6.13"** (covers the `20261206000001_widget_branding` migration on production and the deployment; applies once CI is green and staging has run the release).
  - Commit `dde7aa8`: CI green (quality-and-security-baseline, security-scans). Migration `20261206000001_widget_branding` applied to **staging** (dry run listed only it; 24/24 local = remote; `db lint --linked --level warning` clean). Tag **`v0.6.13`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:23cca1d18f7944ee468dfed35bdc54dae998a3ff007744c15b279fa62ad6b129`
    - `zuvoora-engage-web-staging@sha256:18091f32ba8962e30f14648e307f1d8c28269eb3fa97cc5743eb0267a17b1057`
    - `zuvoora-engage-web-production@sha256:487f80947050a2a4c7f60202ee34a5bb4bb6107f1bfd3a7742ebd2019fe86e5a`
- **v0.6.14 — opening hours were silently dropped (founder report, 2026-12-04):** on staging the chat said the demo clinic "hasn't published its opening hours" although Wuse 2 was published with hours typed in. Cause in the dashboard's branch editor: a **new** branch had no hours section at all, and **editing** a branch without hours showed suggested times (Mon–Sat 08:00–17:00) with "Publish opening hours for this branch" **unticked**, so saving discarded the times without a word; the chat had answered earlier only from the old "Main clinic" branch. Fix (`components/ContentFields.tsx`): the hours section is shown when creating a branch too and is ticked by default, so what is on screen is what is saved; unticking greys the table and shows "Opening hours will not be published for this branch" (CSS `:has()`). Regression in `clinic-admin.spec.ts`: Saturday hours entered on the creation form are saved and answered by the chat. `tsc`, ESLint, build clean; `clinic-admin.spec.ts` + `widget.spec.ts` 10/10. Founder workaround on staging until deployed: tick the box on Wuse 2, Save, Publish.
  - Commit `d086314`: CI green. Tag **`v0.6.14`**. **Written go-ahead (founder, 2026-12-04): "I approve production release v0.6.14"** (replaces the v0.6.13 go-ahead: same `20261206000001_widget_branding` migration plus the branch-editor fix; applies after staging runs v0.6.14).
    - Images workflow success. Digests:
    - `zuvoora-engage-api@sha256:89fabbcf539fd44fd43820efa3b6561ef02cfeb8d176d2755d4c22ad3d3e3dd5`
    - `zuvoora-engage-web-staging@sha256:5c95b86da1994524fa999b7f932b5824f68cc25acdaf892e37b263f98bea841e`
    - `zuvoora-engage-web-production@sha256:440f42c68f6b5a4cdf7355ed579d22c24075183a9de55399afc5f9392b7d0b69`
  - **Staging deployed `v0.6.14`** (founder, 2026-12-04). Claude from outside: health 200 (ready, live, worker), `/docs` 404, dashboard behind Access (302), demo site 200; `/widget/v1/launcher` for the demo clinic → `#0e6e70` / `#ffffff` / "Chat with us" with `Cache-Control: public, max-age=300` and `Access-Control-Allow-Origin: *`; served loader contains the `data-engage-open` handling.
  - Migration `20261206000001_widget_branding` applied to **production** (ref checked; dry run listed only it; 24/24 local = remote; `db lint --linked --level warning` clean), under the v0.6.14 go-ahead.
  - **Production deployed `v0.6.14`** (founder, 2026-12-04): backup immediately before (`backup OK: database 628598 bytes, 0 stored files (10440 bytes), disk 6%`), the same API digest as staging (`89fabbcf…`) and `web-production@sha256:440f42c6…`. Claude from outside: health 200 (ready, live, worker), `/docs` and `/openapi.json` 404, served loader contains the page-button handling, `/widget/v1/launcher` answers (defaults for an unknown key), dashboard `/` and `/login` 200, `/auth/heartbeat` 204, `/platform` without a session → 307 to `/login` (now protected by the proxy as well).
  - **Demo clinic live on staging (founder, 2026-12-04):** website uploaded to Cloudflare Pages and the content from `DEMO_CLINIC_CONTENT.md` entered and published. Claude from outside: page title "ZUVOORA Demo Eye Clinic · Wuse 2, Abuja", 8 `data-engage-open` buttons, the demo clinic's key, `noindex`. As a patient through the public widget API: `frame-config` → booking on, `#0e6e70`, logo present; "What time do you open on Saturday?" → "Wuse 2: open 09:00–14:00 on Saturday 05 December."; "How much is an eye test?" → all six services with the correct ₦ prices; "Do you accept HMO?" → the published FAQ answer. (One synthetic conversation left in the staging inbox.) Possible improvement: a price question naming a service could list only the matching services.
- **v0.6.15 — sharper price answers (founder request, 2026-12-04):** "How much is an eye test?" listed all six services. `services/answering/facts.py` now matches a services question to the clinic's **published** services by meaning (word groups: exam/test/check-up, child/son/daughter, contact lenses, glasses/spectacles/frames, glaucoma, diabetic/retina, screening; specific topics weigh more than the generic exam), still after exact service names, and answers only the best matches (at most 4), e.g. "Comprehensive eye examination: ₦15,000 (about 30 minutes). Children's eye test: ₦10,000 (about 30 minutes)."; for a daughter's eye test only the children's test. Vague questions ("What are your prices?") still list every service, with prices. Which questions are answered from facts is unchanged (same intents); a matched service without a price says so. Tests: `test_answering.py` +8 (mutation-checked: without the matching, they fail); pytest **677 passed, 4 skipped** (incl. the hostile-model evaluation); `ruff` clean.
  - **Written go-ahead (founder, 2026-12-04): "I approve production release v0.6.15"** (no migration; applies once CI is green and staging has run the release).
  - Commit `8ba1116`: CI green. Tag **`v0.6.15`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:53a73de70914ee2de4982b9b47a9f4251d410a64c554321a14dc1ca12618c159`
    - `zuvoora-engage-web-staging@sha256:e1bb39088a4a4c1e43ead2ad0dd79465dc7caff93f6185d1defa80d460821c23`
    - `zuvoora-engage-web-production@sha256:b24c7d05b5299b402daad5c92180505b3ea47f2e9123242629d596266886e348`
  - **Staging and production deployed `v0.6.15`** (founder, 2026-12-04; production backup immediately before: `backup OK: database 628671 bytes, 0 stored files (10440 bytes), disk 6%`). Claude from outside: both APIs `/health/ready` and `/health/worker` 200, `/docs` 404; production `/login` 200. Staging demo chat (public widget API): "How much is an eye test?" → "Comprehensive eye examination: ₦15,000 (about 30 minutes). Children's eye test: ₦10,000 (about 30 minutes)."; "…for my daughter?" → only the children's eye test; "How much are glasses?" → "Glasses and frames: Frames from ₦25,000; lenses priced separately." (Another synthetic conversation in the staging inbox.)
- **Pilot pack (founder request, 2026-12-04):** the founder wants to approach Abuja clinics now and run a free pilot with real data before paying for a lawyer. Plain-English sources in `docs/legal/pilot/` (Pilot Agreement with data-protection, subprocessor and retention schedules; patient privacy notice; clinic one-pager; non-binding interest form; onboarding checklist; the founder's private risk summary with the triggers for hiring a lawyer). Pilot: **free for 2 months**, 7 days' notice, liability cap placeholder ₦500,000, Nigerian law, mediation at the Abuja Multi-Door Courthouse then FCT courts, 24-hour incident notice, export and deletion within 30 days (ADR-046). Generated as branded Word (ZubeVision logo, highlighted blanks, signature blocks) and PDF (Microsoft Word) in `D:\technologies\engage-pilot-pack` by a build script there; the company's RC number is filled in from a private file there and is in no repository file or commit (checked). Every page reviewed as an image (rendered with PyMuPDF in a Python 3.12 venv on the D: drive, at the founder's request); fixes made: blanks inside bold text, clause spacing, signature lines, table widths, blank form cells. Not legal advice: stated in the risk summary and `docs/legal/README.md`. Still to do from the plan: v0.6.16 (per-clinic patient notice served by Engage and linked from the chat; `/privacy` page), the D6 amendment and the founder's second sign-off.
- **v0.6.18 — fold away the chat's panels (founder request, 2026-12-05):** the call-back form ("Ask the clinic team to contact you") covered most of the chat, hiding the reply that led to it, and could not be dismissed. The call-back form and the booking panel now have a header with **Hide ⌄ / Show ⌃** (`aria-expanded`, `aria-controls`; folded = the title row only, typed details kept) and, on the call-back form, a **Close ×** that brings back "Contact the clinic team"; opening or folding a panel scrolls the conversation to the latest message; both panels take at most 50% of the height (was 55–58%). Widget only (`apps/widget/src/frame.ts`, `frame.css`). Tests: Playwright `widget.spec.ts` (hide, show with the typed phone kept, close and reopen; also robust when the file runs alone) and `widget-booking.spec.ts` (fold and unfold a booking step); full Playwright **30/30**; screenshots of the open and folded states checked.
  - Commit `3d675b4`: CI green (`quality-and-security-baseline`, `security-scans`). Tag **`v0.6.18`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:6ebd522798fca6b6fd4cae7cf7da8f54a0a42a1964f0515c4d7e8d4621ed11e2`
    - `zuvoora-engage-web-staging@sha256:6d8874f3bab4b52978e5853327650eaeef87c05298c1baac45075d96d168371d`
    - `zuvoora-engage-web-production@sha256:bb978d9bec082c3bb5774d1bf9a772b997a5fd75612d3bf74e76a5ba3fefa124`
  - **Staging deployed `v0.6.18`** (founder, 2026-12-05). Claude from outside: `/health/ready` and `/health/worker` 200; the served `frame.js` contains the Hide/Show toggle and the Close button, `frame.css` the panel header styles.
  - **Written go-ahead (founder, 2026-12-05): "I approve production release v0.6.18"** (no migration). Production backup immediately before: `backup OK: database 629838 bytes, 0 stored files (10440 bytes), disk 7%`.
  - **Production deployed `v0.6.18`** (founder, 2026-12-05). Claude from outside: API `/health/ready` and `/health/worker` 200, `/docs` 404, `/login` and `/privacy` 200; the served `frame.js` contains the Hide/Show toggle and the Close button.
- **Decision D6 amended and second sign-off (founder, 2026-12-05):** the founder created the Bitwarden "Engage incident contacts" note and chose a deputy, then wrote: "I accept the pilot risks in FOUNDER_RISK_SUMMARY and sign the security checklist for pilot clinics with real data under a signed Pilot Agreement, at most 3 clinics, administrative use only, 2026-12-05." Recorded in `PHASE6_DEPLOYMENT_PLAN.md` (D6: real data only for pilot clinics with a signed Pilot Agreement, at most three, one at a time, administrative use only; lawyer at the first trigger), `PRODUCTION_SECURITY_CHECKLIST.md` (items 47–51 accepted/done, second signature) and `FOUNDER_RISK_SUMMARY.md`. Founder guide **Part 12 — Starting the pilot** added (agreement, clinic creation on the Professional plan as a free trial, set-up with the clinic's team, website snippet, switch-on, check-ins, stopping). Next: the first clinic signs; Claude records each agreement number and switch-on date.
- **Professional email (founder, 2026-12-05):** Zoho Mail's free plan is not offered in Nigeria, so the free route was chosen: Cloudflare Email Routing for `zuvoora.com` and the subdomain `engage.zuvoora.com` (Claude checked beforehand that `zuvoora.com` had no MX or SPF records to replace). Addresses `support@`, `anthony@`, `hello@`, `privacy@`, `security@engage.zuvoora.com` forward to the founder's mailbox; Gmail "Send mail as" for `anthony@`, `support@`, `hello@` through Resend SMTP with a sending-only key `engage-gmail-sendas` (domain-restricted, in Bitwarden). Claude from outside (DNS over HTTPS): `engage.zuvoora.com` and `zuvoora.com` MX → Cloudflare routes 1–3 and SPF `include:_spf.mx.cloudflare.net`; Resend's `send.engage` MX/SPF and `resend._domainkey.engage` DKIM unchanged. Founder: receiving and sending tests passed. Replies count toward Resend's 100 emails a day, shared with the app. Later option: Zoho Mail Lite (one paid mailbox with aliases) by changing the MX records; the addresses stay the same.
- **v0.6.16 — privacy notices (ADR-048, founder request 2026-12-05):** each clinic's patient privacy notice is served by Engage at `/widget/v1/privacy?key=` (published name and contact details only, escaped, no scripts, `frame-ancestors 'none'`, noindex; 404 for an unknown key, a switched-off widget or an inactive clinic; migration `20261207000001_widget_privacy`). The chat shows "Privacy" in its footer and "How your information is used" next to the call-back and booking consent boxes (new tab; frame sandbox gains `allow-popups allow-popups-to-escape-sandbox`). ZubeVision's own notice at `/privacy`, linked from the footer and the demo-request consent box (no registration number). Local results: pgTAP **509/509** (`21_widget_privacy` 6); pytest **680 passed, 4 skipped** (`test_widget_privacy_api.py` 3, mutation-checked: without escaping it fails); Playwright **30/30** (chat link opens the clinic's notice; `/privacy` from the footer, axe and small screens); `ruff`, `eslint`, `tsc` clean. Commit `275dcc3`: CI green.
  - Staging migration `20261207000001_widget_privacy` applied (dry-run first; `migration list` local = remote, 25; `db lint --linked` no schema errors). Tag **`v0.6.16`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:0cb593eb3eded012126c5cbfdb95a3b4bb5664162be9fbaeeb72342577e12d6a`
    - `zuvoora-engage-web-staging@sha256:6fbfd93fcacadf76e6eacf572937242dc01aea97c48e226714c19c33a5f0b967`
    - `zuvoora-engage-web-production@sha256:8baabafa151b81106a12715a934e943edc4c729e6a3823e21a26893bd5b19b79`
  - **Staging deployed `v0.6.16`** (founder, 2026-12-05). Claude from outside: API `/health/ready` and `/health/worker` 200; the frame and loader carry the Privacy link and the popup permission; the demo clinic's notice 200 with "How ZUVOORA Demo Eye Clinic uses your information…", its published phone and website, `noindex`, the strict CSP; an unknown key 404. The staging dashboard `/privacy` sits behind Cloudflare Access (as do all staging dashboard pages).
  - **Found:** Cloudflare's Email Address Obfuscation rewrote `privacy@engage.zuvoora.com` (and would rewrite a clinic's email) into `[email protected]` plus a decoding script, which the notice's CSP blocks, so patients would see no address. Fixed in **v0.6.17**: the notice is wrapped in `<!--email_off-->` markers and sent with `Cache-Control: public, max-age=300, no-transform`; pytest asserts both (680 passed, 4 skipped). Production goes straight to v0.6.17.
  - Commit `e66aa56`: CI green. Tag **`v0.6.17`**; images workflow success. Digests:
    - `zuvoora-engage-api@sha256:5ea05b940ce4415d5f4fe87ce24f4bea4bbd7179216972d09f9ef3770b21d8f4`
    - `zuvoora-engage-web-staging@sha256:eccda6a03026e8bd532c41564ff197ffc5f7d6cd0228ebeee8ed44c7259c1d0a`
    - `zuvoora-engage-web-production@sha256:92d5ce7608a00c1b2dfe96f0c12456f5234dc15b0509ce1518533cd5d87797f6`
  - **Staging deployed `v0.6.17`** (founder, 2026-12-05). Claude from outside: `/health/ready` and `/health/worker` 200; the demo clinic's notice 200 with `Cache-Control: public, max-age=300, no-transform`, `privacy@engage.zuvoora.com` shown as plain text, no `__cf_email__` rewriting and no injected scripts.
  - **Written go-ahead (founder, 2026-12-05): "I approve production release v0.6.17"** (includes v0.6.16; production never ran v0.6.16).
  - Production backup immediately before: `backup OK: database 628718 bytes, 0 stored files (10440 bytes), disk 7%`. Migration `20261207000001_widget_privacy` applied from `engage-prod-ops` (dry-run first; `migration list` 25, local = remote; `db lint --linked` no schema errors).
  - **Production deployed `v0.6.17`** (founder, 2026-12-05). Claude from outside: API `/health/ready` and `/health/worker` 200, `/docs` 404, `/login` 200; `/privacy` 200 ("Privacy notice", no registration number), linked from the homepage footer and the demo-request form; the chat frame carries the Privacy link; the notice for an unknown key 404. On the dashboard's own pages Cloudflare's email obfuscation still rewrites `privacy@…`, decoded by Cloudflare's same-origin script, which the dashboard CSP allows (`script-src 'self'`).
  - **Documentation refresh (2026-12-03):** README (status, deployment and operations, configuration, test results, security model, roadmap), this tracker's status, environments and Phase 6 exit checklist, the phased plan (status per phase and per 6A–6J stage), `SCHEDULED_JOBS.md` (clean-up and retention), the security baseline (controls 13–16), the checklist evidence for production, the deployment plan status, `.env.example` (operations, pool, `CALENDLY_ENABLED`) and `CLAUDE.md` (current phase).
- **Founder steps:** guide 9.9–9.13 (Cal.com, test website and domain verification, chat booking/reschedule/cancel, AI picture reading, staff invitation and password reset).
- **Finding:** Engage records bookings only from its own chat; a booking made directly in Cal.com reaches the webhook, is signature-checked and recorded as `ignored`. Resend bounce/complaint events are not consumed by the app (Resend suppresses such addresses itself); delivery is checked in the Resend dashboard for the pilot.

### Phase 6 exit checklist (status 2026-12-03, end of 6I)

Evidence for each ticked item is in the stage entries above and in
`docs/security/PRODUCTION_SECURITY_CHECKLIST.md` (item numbers in brackets).

Environments and deployment
- [x] Separate staging and production. — Two Supabase projects, two env files, compose projects `engage-staging` / `engage-prod`; production deployed 2026-12-02 (items 12, 21).
- [x] Hardened server (Ubuntu 24.04 LTS): SSH keys only, firewall, automatic security updates, non-root containers, read-only filesystems where possible. — 6B; updates and sudo group re-checked 2026-12-01 (items 1–6, 8).
- [x] Reverse proxy with HTTPS and security headers; dashboard and API on their own subdomains. — Caddy with Cloudflare Origin CA, Full (strict), Authenticated Origin Pulls; SSL Labs A+ (items 13–14).
- [x] Deployment and rollback procedure; secrets in a protected store. — `deploy.sh` (automatic rollback on failure), `PRODUCTION_DEPLOYMENT.md`, `ROLLBACK_AND_RECOVERY.md`; secrets in Bitwarden and root-only env files (items 20, 42).
- [x] Worker and the daily domain re-verification job running as services; job-queue health visible. — Worker container with heartbeat health check and `/health/worker`; hourly operations check (item 11).
- [x] Real visitor IP for rate limits. — `app/middleware.py` trusts only the proxy and dashboard networks (`FORWARDED_ALLOW_IPS`); forged headers ignored (item 15).
- [x] Set `DEMO_REQUEST_NOTIFY_EMAIL` in production (2026-12-02).
- [ ] Publish a reviewed privacy notice and terms and link them from the public footer and the demo form (R5). — v0.6.16/17, live in production 2026-12-05: ZubeVision's notice at `/privacy` (footer and demo form) and each clinic's patient notice linked from the chat (ADR-048); not yet reviewed by a lawyer, terms still drafts.
- [x] Supabase `sb_publishable_` / `sb_secret_` keys; legacy JWT-based keys disabled in production (item 22).

Monitoring, backups and recovery
- [x] Uptime checks with alerts. — UptimeRobot: staging API and worker; production API, worker and dashboard (item 38).
- [x] Structured logs without patient content; alerting on dead jobs, backups, disk, email allowance, worker staleness and AI budget. — Log review 2026-12-02: 0 matches; `httpx` request URLs silenced (items 31, 39; no memory alert, risk accepted).
- [x] Scheduled, encrypted, off-site database and file backups, and a restore drill with timings on staging (9.16). — Production backups nightly since 2026-12-02 (items 35–37).
- [x] Production restore drill. — Passed 2026-12-03 in 74 s (item 37).

Security and data protection
- [x] Malware scanning of uploaded files, failing closed. — ClamAV; live "scanner stopped → upload refused" check 2026-12-02 (item 32).
- [x] Clinic closing, data export and deletion with stored files. — ADR-046, 2026-12-03.
- [x] Data retention policy implemented (conversations, call-backs, appointments, provider events, audit). — ADR-045, `v0.6.10`; periods provisional until the legal review (item 33).
- [ ] Nonce-based Content Security Policy for the dashboard (inline scripts currently allowed for Next.js hydration).
- [x] Container image scanning before deployment. — Trivy gate in `images.yml` and CI (items 9–10).
- [ ] Independent security assessment.
- [x] Secret rotation drill (item 25). — Staging Resend key, 2026-12-03; it also caught a revoked production key, fixed the same day.
- [ ] Privacy notice, terms, data processing agreement, retention schedule and incident runbooks reviewed by qualified professionals. No certification or legal-compliance claim is made.

Integrations confirmed on a public address
- [x] Cal.com webhook signature against real deliveries. — Genuine signed bookings, reschedules and cancellations applied on staging (9.11).
- [x] Calendly. — Not tested live; hidden for the pilot (`CALENDLY_ENABLED` off; item 45).
- [x] AI answers and document reading enabled in staging with credit-limited keys; live evaluation recorded (2026-11-29).

Pilot
- [x] Founder signs the production security checklist. — Signed for production with synthetic data, 2026-12-03 (items 1–46).
- [ ] Pilot acceptance checklist complete; pilot clinics onboarded only after it is signed off (6J). — Signed for pilot clinics with real data on 2026-12-05 (checklist 47–51, D6 amended); no clinic onboarded yet.

## Known issues and notes

- **Password recovery email (found 2026-11-28): resolved 2026-11-29.** A custom `recovery` template linking to `/auth/confirm?token_hash=…&type=recovery` and a "Forgot your password?" flow were added and pushed to both Supabase projects; Playwright `account-recovery.spec.ts` covers it.
- CI on `6f67d54` (a docs-only commit) failed once in the Playwright E2E step. The job log needs a GitHub login, so the failing test is unknown. The same code passed on `e928de1` and on later commits, so it is treated as flaky. Watch for recurrence; if it happens again, capture the Playwright report artifact.
- CI on `67353e5` failed in gitleaks: a false positive. The `private-key` rule matched the PEM header labels quoted in the founder-guide instructions; no key material was committed. The guide was reworded and the fingerprint added to `.gitleaksignore` with the reason (commit `2cddf55`). A local full-history scan is clean.
- `14_usage.test.sql` failed once locally (email meter showed 3 instead of 1, tests 10–11) during the 3g work and passed in every later run, including a fresh stack; the cause was not found. Watch for recurrence.
- pytest emits a Starlette deprecation warning recommending `httpx2` for `TestClient` (non-blocking).
- ESLint 9 is reported as no longer supported upstream; upgrade when `eslint-config-next` supports ESLint 10.
- `apps/worker/` is a placeholder from Phase 0; the worker runs from the API package (`python -m app.worker`).
- The repository is public (GitHub Container Registry packages are public too, decision D8). The founder's personal email, the server IP and the VNC address are never written into it. `main` is protected against force-push and deletion (2026-12-01).
