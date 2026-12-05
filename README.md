# ZUVOORA Engage

**AI-assisted patient engagement for eye clinics — by ZubeVision Technologies Ltd.**

[![quality-and-security-baseline](https://github.com/dr-nzube-anthony-anyanwu/ZUVOORA-ENGAGE/actions/workflows/quality.yml/badge.svg)](https://github.com/dr-nzube-anthony-anyanwu/ZUVOORA-ENGAGE/actions/workflows/quality.yml)
[![security-scans](https://github.com/dr-nzube-anthony-anyanwu/ZUVOORA-ENGAGE/actions/workflows/security.yml/badge.svg)](https://github.com/dr-nzube-anthony-anyanwu/ZUVOORA-ENGAGE/actions/workflows/security.yml)

ZUVOORA Engage is a multi-tenant SaaS platform that lets an eye clinic add its own assistant to
its existing website. The assistant answers patients' administrative questions (opening hours,
prices, services, preparation for visits) **only from information the clinic has approved**,
books appointments in the clinic's own calendar, sends confirmations and reminders, and hands a
conversation to the clinic team whenever a person is needed. Clinic staff manage everything from a
web dashboard; ZubeVision manages clinics, plans and usage from a platform console.

> **Status (2026-12-05):** Phases 0–5 and the design track are complete and accepted. Phase 6 is
> in progress, with stages 6A–6I complete: a fully tested **staging** environment has run since
> 28 November, and **production** went live on 2 December 2026 (now on release `v0.6.18`) at
> [engage.zuvoora.com](https://engage.zuvoora.com). Production has passed its restore and
> secret-rotation drills, and its security checklist was signed by the founder on 3 December for
> **synthetic data only**.
> Next is a free two-month pilot with up to three eye clinics in Abuja (stage 6J). Each clinic signs
> the plain-English Pilot Agreement before real patient data is used; privacy notices for patients
> and for ZubeVision are published (ADR-048). On 5 December the founder allowed real data
> for signed pilot clinics (at most three) and signed the security checklist a second time; a
> lawyer reviews the documents before the first paying clinic.

---

## Contents
- [What it does](#what-it-does)
- [Safety principles](#safety-principles)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Repository layout](#repository-layout)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Testing and quality](#testing-and-quality)
- [Continuous integration](#continuous-integration)
- [Deployment and operations](#deployment-and-operations)
- [Plans and usage](#plans-and-usage)
- [AI usage and cost control](#ai-usage-and-cost-control)
- [Security model](#security-model)
- [Project status and roadmap](#project-status-and-roadmap)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [Ownership and licence](#ownership-and-licence)

---

## What it does

### For patients (website chat widget)
- A chat window on the clinic's **verified** website, isolated in a sandboxed iframe.
- Answers from the clinic's published facts, FAQs, services and approved documents; an honest
  "I don't have that information" when the answer is not there — never an invented one.
- Immediate emergency guidance (e.g. sudden vision loss, chemical splash) and a refusal to give
  diagnoses, medical advice or treatment recommendations.
- Live appointment booking through the clinic's Cal.com account, confirmed only after Cal.com
  confirms it. (A Calendly adapter is built and tested but switched off for the pilot until it has
  been tested live: `CALENDLY_ENABLED`.)
- "Contact the clinic team" call-back requests at any point in the conversation; the call-back and
  booking panels can be hidden, shown again or closed so the conversation stays readable.
- Buttons on the clinic's own page can open the chat (`data-engage-open`), or go straight to the
  booking steps (`data-engage-open="booking"`): the familiar "Book appointment" button, but with
  live times and instant confirmation instead of a callback form.
- The chat carries the clinic's own logo, brand colour and button text.

### For clinic staff (dashboard)
| Area | What staff can do |
|---|---|
| Clinic content | Profile, branches with structured opening hours and holidays, services and prices, FAQs — all with draft → review → publish |
| Documents | Upload PDF, Word, text, Markdown, **photos and scanned PDFs** (read by AI); every extracted text must be reviewed and approved before the assistant can use it |
| Website domains | Register domains and prove ownership with a DNS TXT record; the widget only loads on verified domains, which are re-checked daily |
| Chat widget | Enable the widget, set the greeting, logo, brand colour (readable colours only) and button text, copy the embed snippet, rotate the public key |
| Inbox | Call-back requests and conversations, with the reason for each answer; new → in progress → resolved |
| Scheduling | Connect Cal.com with an API key (Calendly when enabled), choose which appointment types patients may book, set up booking webhooks, 2-hour reminders |
| Appointments | See bookings made through the assistant and cancel them through the provider |
| Team | Invite staff (owner, admin, receptionist, viewer), change roles, revoke access |
| Analytics | Conversations, answer sources, call-backs, bookings; daily trends, AI cost and unanswered topics on higher plans |
| Plan & usage | Current plan, included features, monthly usage against limits |

### Public website
- Homepage telling the product story, with honest feature availability, a scripted demo
  conversation, the four plans (pricing on request) and a roadmap of features still in development.
- "Request a demo" form for clinics (business contact details only, spam-protected); an
  accessibility statement. Checked automatically against WCAG 2.2 AA.

### For ZubeVision (platform console, MFA required)
- Create and suspend clinics, assign plans and per-clinic overrides, edit the plan catalogue.
- Download a clinic's complete data export (records and uploaded files, as a ZIP) and close a
  clinic for good: access and chat stop at once, and the clinic and its files are deleted
  automatically after 30 days, or sooner on request.
- Platform overview: per-clinic usage, AI cost and estimated monthly revenue.
- Demo requests from the public website (kept for 12 months).

### Background work (worker)
- Durable Postgres job queue: booking confirmations and clinic alerts, 24-hour and optional
  2-hour reminders, cancellation notices, call-back alerts, quota alerts, booking reconciliation.
- Every job re-checks the current state before sending (a cancelled booking never gets a reminder).
- Daily website-domain re-verification.
- Hourly operations check: missing or shrunken backups, disk nearly full, failed jobs, email
  allowance, AI budget; one alert email a day to the operator, codes and counts only.
- Hourly clean-up and **automatic deletion of personal data** past its retention period
  ([scheduled jobs](docs/operations/SCHEDULED_JOBS.md)).

## Safety principles
1. **Administrative only.** The assistant never diagnoses, prescribes or interprets symptoms; safety
   rules run before any AI model and override it.
2. **Grounded or silent.** Answers come only from content the clinic has published or approved; an
   output guard rejects numbers, links or contact details that are not in the clinic's sources.
3. **A human is always one click away.**
4. **No false confirmations.** A booking is confirmed to the patient only after the provider
   confirms it; uncertain outcomes are reconciled and handed to staff.
5. **Tenant isolation everywhere.** Enforced by PostgreSQL Row-Level Security *and* the API — never
   by the browser.
6. **Minimum data to AI.** Only published clinic content and the visitor's question are sent to a
   model, through zero-data-retention providers that do not train on the data. Patients cannot
   upload files.
7. **Kept no longer than needed.** Conversations, call-back requests and appointments are deleted
   automatically 12 months after their last activity; logs never contain message text or
   contact details.

## Architecture

```mermaid
flowchart LR
  subgraph Clinic website
    W[Chat widget<br/>sandboxed iframe]
  end
  subgraph Staff
    D[Dashboard<br/>Next.js]
  end
  W -- public widget API --> A[API<br/>FastAPI]
  D -- server-side calls --> A
  A -- per-request role + RLS --> P[(Supabase Postgres<br/>RLS, pgTAP-tested)]
  D -- sign-in --> SA[Supabase Auth<br/>ES256 JWT, TOTP MFA]
  A -- private originals --> S[(Supabase Storage)]
  A -- grounded prompts, ZDR --> O[OpenRouter<br/>pinned models]
  A -- slots / bookings --> C[Cal.com / Calendly]
  C -- signed webhooks --> A
  K[Worker<br/>Postgres job queue] --> P
  K -- transactional email --> R[Resend]
```

- **API** (`apps/api`): the only component with database credentials. Each request verifies the
  user's JWT, then runs inside a transaction that switches to a restricted database role
  (`engage_app` for staff, `engage_widget` for the public widget, `engage_jobs` for the worker), so
  RLS applies to every query.
- **Dashboard** (`apps/web`): Next.js Server Components and Server Actions; no secrets in the
  browser (a build step fails if one appears in browser bundles).
- **Widget** (`apps/widget`): a tiny loader and an iframe page served by the API with a
  `frame-ancestors` policy listing only the clinic's verified domains.
- **Worker**: the same Python package as the API (`python -m app.worker`), claiming jobs with
  `SKIP LOCKED` leases, retries with backoff and idempotency keys.

Design decisions are recorded as ADRs in [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md).

## Technology stack

| Layer | Technology |
|---|---|
| API | Python 3.12, FastAPI, Pydantic v2, psycopg 3 (connection pool), PyJWT (ES256 via JWKS) |
| Dashboard | Next.js 16, React 19, TypeScript |
| Widget | Plain TypeScript (no framework), served by the API |
| Database | Supabase (PostgreSQL 17, Auth, Storage), Row-Level Security, pgTAP tests |
| AI | OpenRouter (server-side only), pinned primary + backup models per tier |
| Document parsing | pypdf, python-docx, Pillow, PDFium (`pypdfium2`) in an isolated, resource-limited subprocess |
| Scheduling | Cal.com API v2, Calendly API (adapter), HMAC-verified webhooks |
| Email | Resend (idempotent sends, non-production recipient allowlist) |
| Jobs | PostgreSQL queue + Python worker (no Redis) |
| Encryption | AES-256-GCM for third-party credentials (`cryptography`), key rotation supported |
| Testing | pytest, pgTAP, Playwright (Chromium), Ruff, ESLint, TypeScript |
| Security scanning | Semgrep (OWASP Top 10), gitleaks, Trivy, bundle-secret scan |
| Delivery | Docker (non-root, read-only images pinned by digest), Docker Compose, GitHub Actions, GitHub Container Registry |
| Hosting and edge | Contabo VPS (Ubuntu 24.04 LTS, EU), Cloudflare (DNS, proxy, Origin CA, Authenticated Origin Pulls, Access on staging), Caddy reverse proxy |
| Upload scanning | ClamAV (clamd), failing closed |
| Backups | `pg_dump` + Storage export, encrypted with `age`, uploaded to Backblaze B2 (write-only key, Object Lock) |
| Monitoring | UptimeRobot (HTTP checks), worker heartbeat, hourly operations check with email alerts |

## Repository layout

```text
apps/
  api/            FastAPI application, background worker and scheduled jobs (Python package `app`)
    app/routes/       HTTP endpoints (staff, platform, public widget, webhooks)
    app/services/     AI gateway, answering pipeline, extraction, scheduling, email, entitlements
    app/jobs/         Scheduled jobs (daily domain re-verification)
    tests/            Unit tests and integration tests (against local Supabase)
  web/            Next.js staff dashboard and platform console
    e2e/              Playwright end-to-end tests and local fakes (Cal.com, OpenRouter, test sites)
  widget/         Embeddable chat widget (loader + iframe)
  worker/         Placeholder; the worker lives in apps/api (python -m app.worker)
supabase/
  migrations/     Database schema, roles, RLS policies and functions (25 migrations)
  tests/          pgTAP tests (tenancy, RLS, audit, jobs, booking, plans, usage, document AI,
                  demo requests, operations monitoring, data retention,
                  clinic closure)
  templates/      Auth email templates
docs/             Product, architecture, security, operations, decisions and evaluations
prompts/          Master and phase prompts used to build the system
scripts/          Repository tooling (local environment file generation)
deploy/           Server deployment (Phase 6): hardened Compose file, Caddy edge proxy, env
                  templates, preflight / deploy / backup / restore-check / log-review scripts,
                  systemd backup timer
.github/workflows CI: quality-and-security-baseline, security-scans, images (release tags)
docker-compose.yml Local container build of API, dashboard and worker (servers use deploy/)
```

## Getting started

Everything runs locally against a Supabase stack in Docker. No cloud accounts or real secrets are
needed for development. **Use synthetic data only.**

### Prerequisites
- Python 3.12
- Node.js 24 LTS (see `.nvmrc`)
- Docker Desktop (running)
- Git

### Start and stop (every day)

After the [first-time setup](#first-time-setup) below, open **three PowerShell terminals**
(in VS Code: Terminal → New Terminal) and run one block in each, in this order:

**Terminal 1 — database** (wait until it prints the local URLs)
```powershell
cd D:\technologies\ZUVOORA-ENGAGE
npm run db:start
```

**Terminal 2 — API / backend** (wait for `Application startup complete`)
```powershell
cd D:\technologies\ZUVOORA-ENGAGE\apps\api
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8073
```

**Terminal 3 — website and dashboard / frontend** (wait for `Ready`)
```powershell
cd D:\technologies\ZUVOORA-ENGAGE\apps\web
npm run dev
```

**Optional terminal 4 — background worker** (emails, reminders and alerts; locally emails are only
logged)
```powershell
cd D:\technologies\ZUVOORA-ENGAGE\apps\api
.\.venv\Scripts\python.exe -m app.worker
```

Then open:

| What | Address |
|---|---|
| Public website | http://localhost:3073 |
| Clinic and platform sign-in | http://localhost:3073/login |
| API health | http://127.0.0.1:8073/health/ready |
| Supabase Studio (local database) | http://127.0.0.1:54323 |
| Mailpit (local emails, e.g. invitations) | http://127.0.0.1:54324 |

**To stop:** press `Ctrl+C` in terminals 2, 3 and 4, then run `npm run db:stop` in terminal 1
(your local data is kept for next time).

If the drive letter of the SSD changes, replace `D:` in the paths. Troubleshooting (ports already
in use, Docker not running, PowerShell script policy):
[`docs/operations/LOCAL_DEVELOPMENT.md`](docs/operations/LOCAL_DEVELOPMENT.md#troubleshooting).

### First-time setup

Run once on a new machine (or after deleting `.venv` / `node_modules`).

1. **Database and local settings** (repository root)
   ```powershell
   cd D:\technologies\ZUVOORA-ENGAGE
   npm ci                 # installs the pinned Supabase CLI
   npm run db:start       # Postgres, Auth, Storage, Mailpit; applies migrations and the local seed
   npm run env:local      # writes apps/api/.env and apps/web/.env.local for the LOCAL stack only
   ```
   `env:local` refuses to target anything but localhost, never overwrites existing files and never
   prints keys. The first `db:start` downloads several GB of container images.
2. **API**
   ```powershell
   cd apps\api
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
   ```
3. **Website and dashboard**
   ```powershell
   cd ..\web
   npm ci
   ```
4. **Chat widget** (served by the API; rebuild after changing `apps/widget`)
   ```powershell
   cd ..\widget
   npm ci
   npm run build
   ```
5. **First sign-in.** Sign-up is disabled (invitation only). Create a user in local Studio,
   register it as a platform admin, sign in and enrol two-factor authentication at `/mfa` — see
   [`docs/operations/LOCAL_DEVELOPMENT.md`](docs/operations/LOCAL_DEVELOPMENT.md#4-create-a-local-platform-admin-to-try-the-dashboard).

### Demonstrating the product
To show the whole product to clinics (public website, patient chat on a sample clinic website,
booking, inbox, dashboard and platform console), follow the step-by-step
[**Demo guide**](docs/operations/DEMO_GUIDE.md). Two helper commands prepare a local demo:
`npm run demo:setup` (sample clinic and demo accounts) and `npm run demo:site` (sample clinic website).

### Docker Compose
`docker-compose.yml` builds the API, dashboard and worker images locally (all run as non-root
users). It needs a root `.env` created from `.env.example`. Servers do **not** use it: staging and
production run the hardened `deploy/compose.yml` with released images pinned by digest (see
[Deployment and operations](#deployment-and-operations)).

## Configuration

All configuration is through environment variables. [`.env.example`](.env.example) lists every
variable with safe placeholder values; real values live only in gitignored files or a deployment
secret store and must never be committed or pasted into issues, logs or chat.

| Group | Variables | Notes |
|---|---|---|
| Application | `APP_ENV`, `APP_NAME`, `LOG_LEVEL`, `API_PORT`, `WEB_PORT`, `API_CORS_ORIGINS`, `DASHBOARD_URL`, `PUBLIC_API_URL` | `APP_ENV` = development, test, staging or production; staging/production enforce https and required secrets |
| Supabase | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, `DATABASE_URL` | The secret key and database URL are server-only |
| Widget | `WIDGET_TOKEN_SECRET`, `WIDGET_ALLOW_HTTP_FRAMES` | HTTP frames are refused outside development/test |
| AI answers | `AI_ENABLED`, `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL`, `AI_STANDARD_MODELS`, `AI_COMPLEX_MODELS`, `AI_TIMEOUT_SECONDS`, `AI_MAX_OUTPUT_TOKENS` | Off by default; use a dedicated key with its own credit limit |
| AI document reading | `AI_VISION_ENABLED`, `AI_VISION_MODELS`, `AI_VISION_MAX_PAGES`, `AI_VISION_MAX_OUTPUT_TOKENS`, `AI_VISION_TIMEOUT_SECONDS` | Separate switch, off by default |
| AI budgets | `AI_BUDGET_TENANT_DAILY_USD`, `AI_BUDGET_GLOBAL_DAILY_USD`, `AI_BUDGET_GLOBAL_MONTHLY_USD`, `AI_MAX_PROMPT_USD_PER_MTOK`, `AI_MAX_COMPLETION_USD_PER_MTOK` | Checked before every model call |
| Email | `EMAIL_DELIVERY`, `RESEND_API_KEY`, `EMAIL_FROM`, `EMAIL_ALLOWED_RECIPIENTS`, `WORKER_POLL_SECONDS` | `EMAIL_DELIVERY=log` (default) never sends; outside production only allowlisted recipients receive email |
| Scheduling | `CALCOM_API_URL`, `INTEGRATIONS_ENCRYPTION_KEY`, `INTEGRATIONS_ENCRYPTION_KEY_PREVIOUS`, `CALENDLY_ENABLED` | The encryption key protects clinics' provider credentials at rest; Calendly is off unless enabled |
| Domains | `DNS_RESOLVERS`, `DNS_TIMEOUT_SECONDS`, `DOMAIN_VERIFY_COOLDOWN_SECONDS` | |
| Demo requests | `DEMO_REQUEST_NOTIFY_EMAIL` | The operator address notified of new demo requests (no contact details in the email) |
| Server deployment | `FORWARDED_ALLOW_IPS`, `CLAMAV_HOST`, `CLAMAV_PORT`, `CLAMAV_TIMEOUT_SECONDS`, `MALWARE_SCAN_REQUIRED`, `WORKER_HEARTBEAT_FILE`, `WORKER_RUN_SCHEDULES` | Required in staging and production; `deploy/env/*.env.example` are the per-environment templates |
| Operations | `OPS_ALERT_EMAIL`, `OPS_EXPECT_BACKUPS` | Hourly operations check and its daily alert email |
| Database pool | `DB_POOL_MIN_SIZE`, `DB_POOL_MAX_SIZE`, `DB_POOL_TIMEOUT_SECONDS`, `DB_CONNECT_TIMEOUT_SECONDS` | Fail fast in a database outage |

The dashboard receives only browser-safe values (`NEXT_PUBLIC_SUPABASE_URL`,
`NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`) plus the server-side API address.

## Testing and quality

| Suite | Command | Scope | Current result* |
|---|---|---|---|
| Database (pgTAP) | `npm run db:test` | Roles, RLS and cross-tenant denial, audit immutability, content publishing, domains, documents, widget access, retrieval, jobs, scheduling, bookings, webhooks, plans, usage metering, document AI, demo requests, operations monitoring, data retention, clinic closure, branding, privacy notice | 509 / 509 |
| API (pytest) | `cd apps/api; pytest` | Unit tests (JWT verification, extraction with malicious samples, AI guard and routing, providers, encryption, webhooks, vision, logging) and integration tests through the real API and local Supabase | 680 passed, 4 skipped (Linux-only, live ClamAV in CI) |
| End-to-end (Playwright) | `cd apps/web; npm run build; npm run test:e2e` | Real browser → dashboard → API → database, with local fakes for Cal.com and OpenRouter and two test "clinic websites" for cross-site embedding; account recovery; axe WCAG 2.2 AA checks on public pages, dashboard and widget | 30 / 30 |
| AI evaluation | `pytest tests/integration/test_evaluation.py` (hostile-model mode, part of every run and CI; the capped live mode runs only with `EVAL_LIVE=1` and a dedicated key) | 46 synthetic cases: emergency, medical-advice safety, prompt injection, tenant isolation, answer quality | 100% in the safety categories; 93.8% quality (live run) |
| Lint / types | `ruff check .`, `npm run lint`, `npm run typecheck` | | clean |
| Secret leakage | `npm run check:bundle` | Fails the build if a server secret reaches browser files | pass |

\* Local results recorded on 2026-12-05; see [`docs/operations/IMPLEMENTATION.md`](docs/operations/IMPLEMENTATION.md).

Security testing of the deployed system (stage 6H, staging): external port scans, OWASP ZAP
baseline and active API scans (0 FAIL), malicious uploads (active-content PDF, macro Word file,
zip bomb, EICAR), cross-clinic access attempts, forged proxy headers and failure drills (worker
stopped, database unreachable, AI unreachable, email provider rejecting). Production: SSL Labs
grade **A+**.

Additional practices:
- **Mutation checks**: key safeguards (tenant filters, budget checks, signature verification,
  metadata stripping, plan gates) are deliberately broken to prove a test fails, then restored.
- **No real model calls or emails in tests**: AI is forced off and replaced by a fake gateway;
  email defaults to log-only.
- Integration and E2E tests refuse to run against anything but a local Supabase and clean up the
  synthetic users, clinics and files they create.

## Continuous integration

GitHub Actions on every push to `main` (actions pinned to commit SHAs):

| Workflow | Jobs |
|---|---|
| `quality-and-security-baseline` | `database-and-api` (local Supabase, schema lint, pgTAP, Ruff, pip-audit, pytest incl. hostile AI evaluation, Playwright E2E), `web` (npm audit, lint, typecheck, build, bundle-secret scan), `widget` (npm audit, build), `deployment` (Compose hardening policy, shellcheck, preflight tests, real ClamAV EICAR test, image builds and Trivy image scans), `secrets` (gitleaks) |
| `security-scans` | Semgrep (OWASP Top 10, pinned container), Trivy filesystem scan; also scheduled |
| `images` | On a release tag only: build, Trivy-scan (vulnerabilities and secrets) and publish the container images to GHCR by digest (never deploys) |

Database migrations are applied to the cloud projects only after CI is green: dry run, apply, then
schema lint — staging first, production after the founder approves. `main` is protected against
force-pushes and deletion.

## Deployment and operations

| | Staging | Production |
|---|---|---|
| Dashboard | `staging-engage.zuvoora.com` (behind Cloudflare Access) | `engage.zuvoora.com` |
| API and widget | `staging-api-engage.zuvoora.com` | `api-engage.zuvoora.com` |
| Database | Supabase project (eu-west-1) | Separate Supabase project (eu-west-1) |
| Email | Resend; only allow-listed test inboxes receive mail | Resend; no allow-list |
| Data | Synthetic only | Synthetic only until the legal review |

```mermaid
flowchart LR
  U[Browsers and clinic websites] --> CF[Cloudflare<br/>DNS, TLS, proxy]
  CF -- Full strict + client certificate --> C[Caddy<br/>VPS ports 80/443]
  C --> A[api] & W[web]
  A --- K[worker]
  A --- V[ClamAV]
  A & K --> P[(Supabase<br/>staging / production)]
  B[backup.sh nightly] -- encrypted with age --> B2[(Backblaze B2<br/>write-only key)]
  UR[UptimeRobot] --> CF
```

- **Server:** one hardened Contabo VPS (SSH keys only, firewall allowing 22/80/443, fail2ban,
  automatic security updates). Both environments run as separate Compose projects on private
  networks; no container publishes a port. Caddy accepts connections only from Cloudflare
  (Authenticated Origin Pulls).
- **Releases:** a release tag builds and scans the images; the founder deploys on the server with
  `deploy/scripts/deploy.sh <env> <api-digest> <web-digest>`, which checks the settings
  (`preflight.sh`), waits for every service to be healthy, runs smoke checks and rolls back by
  itself on failure. Staging always runs a release before production.
- **Backups:** nightly `pg_dump` of the database plus every stored file, encrypted on the server
  with the public key only, uploaded with a write-only key and kept 30 days under Object Lock. Only
  the founder's offline private key can read them; a restore drill proves a copy is complete.
- **Monitoring and alerts:** uptime checks every 5 minutes on the API, the worker and the
  dashboard; an hourly operations check emails the operator about missing backups, disk space,
  failed jobs, email allowance and AI budget.
- **Data retention:** an hourly job deletes conversations, call-back requests and appointments 12
  months after their last activity, provider events after 90 days and audit events after 24
  months (ADR-045; periods provisional until the legal review).
- **Privacy of logs:** no message text, no query strings at the proxy and no outgoing-request URLs;
  `deploy/scripts/log-review.sh` checks a day of logs and prints counts only.

Procedures: [production deployment](docs/operations/PRODUCTION_DEPLOYMENT.md),
[rollback and recovery](docs/operations/ROLLBACK_AND_RECOVERY.md),
[scheduled jobs](docs/operations/SCHEDULED_JOBS.md),
[founder guide](docs/operations/PHASE6_FOUNDER_GUIDE.md).

## Plans and usage

| | Essentials | Professional | Premium | Full ZUVOORA |
|---|---|---|---|---|
| Website chat, knowledge base, AI answers, inbox & call-backs | ✓ | ✓ | ✓ | ✓ |
| Live online booking | ✓ | ✓ | ✓ | ✓ |
| AI reading of photos / scanned documents | ✓ | ✓ | ✓ | ✓ |
| Appointment reminders | — | ✓ | ✓ | ✓ |
| Basic analytics | ✓ | ✓ | ✓ | ✓ |
| Full analytics | — | ✓ | ✓ | ✓ |
| WhatsApp *(not yet available)* | — | ✓ | ✓ | ✓ |
| Voice AI *(not yet available)* | — | — | ✓ | ✓ |
| ZUVOORA ecosystem *(not yet available)* | — | — | — | ✓ |

- Monthly limits per plan cover chat messages, AI spend, emails and bookings; totals cover
  documents, staff seats, website domains and branches. Platform admins can override any feature
  or limit per clinic.
- Usage is metered by database triggers on the events themselves, so it cannot drift.
- Over a limit: **soft for safety, hard for cost** — AI answers and new bookings pause, while
  published-information answers, emergency guidance, call-backs and emails about existing bookings
  continue. Owners are alerted once at 80% and once at 100%.
- Plans are assigned by ZubeVision; online payments are not part of the system yet.

## AI usage and cost control
- **Off by default.** Chat answers (`AI_ENABLED`) and document reading (`AI_VISION_ENABLED`) are
  separate switches.
- **Deterministic first.** Emergency rules, medical-advice refusals, structured facts and verbatim
  FAQ answers are handled without any model; the model is used only when needed.
- **Pinned models with backups** per tier (standard, complex, vision), routed by OpenRouter with
  `zdr` (zero data retention), `data_collection: deny` and a provider price cap on every request.
- **Budgets checked before every call** against the usage ledger — per clinic per day, platform
  per day and per month — plus each plan's monthly AI allowance. Worst-case cost is recorded for
  timeouts.
- **Document reading**: photos and scanned pages are re-encoded (no EXIF/GPS or other metadata),
  read one page per call, and the result must be approved by a person before use.
- Measured costs (synthetic tests, 2026-11-22): a grounded chat answer ≈ $0.00004; one scanned page
  ≈ $0.00004 with the primary vision model.

## Security model
- **Authentication:** Supabase Auth, invitation-only accounts, strong password policy, TOTP MFA
  (required for platform admins). The API verifies ES256 JWTs against the project's JWKS. The
  dashboard signs people out after 15 minutes without activity, with a warning one minute before.
- **Authorisation:** the tenant comes from the URL path and is checked against the user's
  membership and role server-side; the database enforces the same rules with RLS (forced on every
  tenant table) under restricted, non-login roles. Browser-supplied tenant ids, roles or plans are
  never trusted.
- **Audit:** append-only audit events written in the same transaction as the action.
- **Uploads:** type detected from file bytes, active content (scripts, macros, embedded files)
  refused, parsing in an isolated subprocess with no secrets and resource limits; originals stored
  privately.
- **Widget:** loads only on verified domains (`frame-ancestors`), short-lived signed tickets and
  conversation tokens, rate limits on every public endpoint.
- **Third-party credentials:** encrypted with AES-256-GCM bound to the clinic and record; never
  returned by the API or shown again.
- **Webhooks:** HMAC verification over the raw body, freshness window, exactly-once processing.
- **Uploads are virus-scanned** (ClamAV) before parsing; if the scanner is unavailable, uploads
  are refused.
- **Edge:** Cloudflare in front of the server with strict TLS and client-certificate checks; TLS
  1.2+ only, HSTS, a Content Security Policy and no framing of the dashboard.
- **Data protection:** automatic deletion past the retention periods; logs without personal data.
- **Supply chain:** pinned dependencies and GitHub Actions, non-root read-only containers pinned
  by digest, Semgrep, Trivy and gitleaks in CI.

Details: [`docs/security/TENANCY_AND_RLS.md`](docs/security/TENANCY_AND_RLS.md),
[`docs/security/SECURITY_BASELINE.md`](docs/security/SECURITY_BASELINE.md),
[`docs/operations/FAILURE_MODES.md`](docs/operations/FAILURE_MODES.md).

## Project status and roadmap

| Phase | Scope | Status |
|---|---|---|
| 0 | Environment and repository validation | ✅ Accepted |
| 1 | Secure foundation: auth, tenancy, RBAC, RLS, audit | ✅ Accepted |
| 2 | Clinic administration: content, domains, documents, team | ✅ Accepted |
| 3 | Widget, chat, retrieval, AI answers, evaluation, inbox, document AI (3g) | ✅ Accepted |
| 4 | Scheduling (Cal.com, Calendly), booking, webhooks, reminders, email | ✅ Accepted |
| 5 | Plans, entitlements, usage metering, quotas, analytics | ✅ Accepted |
| 6 | Hardening, deployment, monitoring, backups, legal review, pilot | ⏳ In progress: 6A–6I complete (production live with synthetic data, checklist signed 2026-12-03); pilot (6J) waits for the legal review |
| 7 | WhatsApp, voice AI, ZUVOORA ecosystem integration | Not started; each needs its own business case and threat review |

Phase 6 stages and their status: [`docs/operations/PHASED_IMPLEMENTATION_PLAN.md`](docs/operations/PHASED_IMPLEMENTATION_PLAN.md);
full plan and readiness report: [`docs/operations/PHASE6_DEPLOYMENT_PLAN.md`](docs/operations/PHASE6_DEPLOYMENT_PLAN.md).

Done in Phase 6 so far: separate staging and production, hardened server, Cloudflare edge with
strict TLS, release images scanned and pinned by digest, virus scanning of uploads, encrypted
off-site backups with a passed restore drill, uptime monitoring and operations alerts, security
testing (ZAP, scans, malicious uploads, failure drills), automatic data retention, a log privacy
review, production restore and secret-rotation drills, SSL Labs A+, Calendly switched off until
it can be tested live, and the founder's sign-off of the production security checklist for
synthetic data (items 1–46). Since then: closing a clinic with a full data export and deletion
(ADR-046), clinic branding, "Book appointment" buttons and idle sign-out (ADR-047), sharper price
answers, the pilot pack (`docs/legal/pilot/`), professional addresses (`support@`, `privacy@`,
`security@engage.zuvoora.com`) and the published privacy notices: ZubeVision's at
[`/privacy`](https://engage.zuvoora.com/privacy) and each clinic's patient notice, linked from the
chat (ADR-048). And in the chat, the call-back and booking panels can be hidden, shown again or
closed, so the conversation stays readable (v0.6.18).

Cleared for the pilot (2026-12-05): the founder allowed real data for pilot clinics with a signed
Pilot Agreement (at most three, one at a time, administrative use only), accepted the risks of
starting without a lawyer in writing
([`FOUNDER_RISK_SUMMARY.md`](docs/legal/pilot/FOUNDER_RISK_SUMMARY.md)) and signed the
[production security checklist](docs/security/PRODUCTION_SECURITY_CHECKLIST.md) a second time
(items 47–51).

Still open:
- A lawyer's review of the legal documents in [`docs/legal/`](docs/legal/README.md) at the first
  trigger: the first paying clinic, more than three clinics, any incident, dispute or letter from
  the NDPC. Retention periods stay provisional until then.
- A nonce-based Content Security Policy; an independent security assessment.
- Pilot onboarding of three clinics, one at a time (6J).

Not built yet (shown in plans as "not yet available"): WhatsApp, voice AI, ZUVOORA ecosystem
integration, online payments.

## Documentation

| Topic | Document |
|---|---|
| Start here (Windows) | [`docs/operations/START_HERE_WINDOWS.md`](docs/operations/START_HERE_WINDOWS.md) |
| **Demo guide (step by step, end to end)** | [`docs/operations/DEMO_GUIDE.md`](docs/operations/DEMO_GUIDE.md) |
| Demo clinic content (staging website and dashboard) | [`docs/operations/DEMO_CLINIC_CONTENT.md`](docs/operations/DEMO_CLINIC_CONTENT.md) |
| Local development | [`docs/operations/LOCAL_DEVELOPMENT.md`](docs/operations/LOCAL_DEVELOPMENT.md) |
| Implementation tracker and evidence | [`docs/operations/IMPLEMENTATION.md`](docs/operations/IMPLEMENTATION.md) |
| Phased plan | [`docs/operations/PHASED_IMPLEMENTATION_PLAN.md`](docs/operations/PHASED_IMPLEMENTATION_PLAN.md) |
| **Phase 6 deployment plan and readiness report** | [`docs/operations/PHASE6_DEPLOYMENT_PLAN.md`](docs/operations/PHASE6_DEPLOYMENT_PLAN.md) |
| **Phase 6 founder guide (step by step)** | [`docs/operations/PHASE6_FOUNDER_GUIDE.md`](docs/operations/PHASE6_FOUNDER_GUIDE.md) |
| Contabo VPS inspection and hardening | [`docs/operations/CONTABO_VPS_SETUP.md`](docs/operations/CONTABO_VPS_SETUP.md) |
| Staging and production deployment | [`docs/operations/PRODUCTION_DEPLOYMENT.md`](docs/operations/PRODUCTION_DEPLOYMENT.md) |
| Rollback, backups and recovery | [`docs/operations/ROLLBACK_AND_RECOVERY.md`](docs/operations/ROLLBACK_AND_RECOVERY.md) |
| Incident response runbook (draft) | [`docs/operations/INCIDENT_RESPONSE.md`](docs/operations/INCIDENT_RESPONSE.md) |
| Support procedure for the pilot (draft) | [`docs/operations/SUPPORT_PROCEDURE.md`](docs/operations/SUPPORT_PROCEDURE.md) |
| Production security checklist (go / no-go) | [`docs/security/PRODUCTION_SECURITY_CHECKLIST.md`](docs/security/PRODUCTION_SECURITY_CHECKLIST.md) |
| **Legal drafts for review** (privacy notice, patient notice template, terms, DPA) | [`docs/legal/`](docs/legal/README.md) |
| **Pilot pack** (Pilot Agreement, patient notice, clinic one-pager, onboarding checklist, founder risk summary) | [`docs/legal/pilot/`](docs/legal/pilot/) |
| Architecture decisions (ADR-001 – ADR-048) | [`docs/decisions/DECISION_LOG.md`](docs/decisions/DECISION_LOG.md) |
| Product requirements | [`docs/product/PRD.md`](docs/product/PRD.md), [`docs/product/PRD_FULL.md`](docs/product/PRD_FULL.md) |
| Architecture and security design | [`docs/architecture/`](docs/architecture/) |
| Tenancy, authorisation and RLS | [`docs/security/TENANCY_AND_RLS.md`](docs/security/TENANCY_AND_RLS.md) |
| Failure modes | [`docs/operations/FAILURE_MODES.md`](docs/operations/FAILURE_MODES.md) |
| Scheduled jobs, clean-up and data retention | [`docs/operations/SCHEDULED_JOBS.md`](docs/operations/SCHEDULED_JOBS.md) |
| Security baseline | [`docs/security/SECURITY_BASELINE.md`](docs/security/SECURITY_BASELINE.md) |
| Cloud database setup | [`docs/operations/SUPABASE_CLOUD_SETUP.md`](docs/operations/SUPABASE_CLOUD_SETUP.md) |
| Provider setup checklist | [`docs/operations/PROVIDER_SETUP_CHECKLIST.md`](docs/operations/PROVIDER_SETUP_CHECKLIST.md) |
| AI evaluation report | [`docs/evaluations/PHASE3_LIVE_EVALUATION_2026-11-22.md`](docs/evaluations/PHASE3_LIVE_EVALUATION_2026-11-22.md) |
| Design system, brand and logo | [`docs/design/DESIGN_SYSTEM.md`](docs/design/DESIGN_SYSTEM.md), [`docs/brand/`](docs/brand/) |
| Homepage content and claims | [`docs/design/HOMEPAGE_CONTENT.md`](docs/design/HOMEPAGE_CONTENT.md) |
| Commercial strategy | [`docs/commercial/`](docs/commercial/) |
| Build prompts | [`prompts/MASTER_BUILDER_PROMPT.md`](prompts/MASTER_BUILDER_PROMPT.md), [`CLAUDE.md`](CLAUDE.md) |

## Contributing

Non-negotiable rules for every change:
- Keep this repository separate from the existing ZUVOORA project.
- Never trust browser-supplied tenant ids, roles, plans or permissions; enforce access in the API
  **and** in RLS.
- Never put server secrets (Supabase secret key, OpenRouter, Resend, encryption keys) in browser
  code, commits, logs or tickets. Use `.env.example` placeholders only.
- Never use real patient data in development or tests.
- The assistant is administrative, never diagnostic or prescriptive.
- A booking is confirmed only after the provider confirms it; reminders are durable, idempotent
  and re-check the booking before sending.
- Every feature ships with security and tenancy tests (pgTAP and/or API integration), and the full
  suites, lint and scans must pass before merging.
- Record significant decisions as ADRs and update the implementation tracker with the exact
  commands run and their results.
- Complete one phase and its acceptance criteria before starting the next.

## Ownership and licence

© ZubeVision Technologies Ltd. All rights reserved. No open-source licence has been granted for
this code. ZUVOORA, ZUVOORA Engage and related names are product names of ZubeVision Technologies
Ltd.
