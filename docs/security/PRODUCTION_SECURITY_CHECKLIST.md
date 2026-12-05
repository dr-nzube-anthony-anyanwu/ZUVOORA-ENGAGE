# Production Security Checklist (go / no-go before pilot clinics)

Every box must be ticked, with evidence recorded in `docs/operations/IMPLEMENTATION.md`, before
a pilot clinic is onboarded. Items not done are marked **risk accepted** with the founder's name
and date, or the pilot waits. Finding IDs (R1–R21) refer to
[PHASE6_DEPLOYMENT_PLAN.md](../operations/PHASE6_DEPLOYMENT_PLAN.md) §4.

**Status (2026-12-05): signed by the founder a second time, for pilot clinics with real data.**
Items 1–46 were signed for synthetic data on 2026-12-03 (three of them as founder risk acceptances).
Items 47–51 were completed or accepted on 2026-12-05: "I accept the pilot risks in FOUNDER_RISK_SUMMARY and sign the security checklist for pilot clinics with real data under a signed Pilot Agreement, at most 3 clinics, administrative use only, 2026-12-05." Conditions: a signed
Pilot Agreement before a clinic's chat is switched on, at most three clinics, one at a time,
administrative use only; a lawyer reviews the documents at the first trigger in
`docs/legal/pilot/FOUNDER_RISK_SUMMARY.md`. This checklist does not amount to a certification or a
statement of legal compliance.

## Evidence review (Claude, 2026-12-01, end of 6H; updated 2026-12-03 during 6I, both environments on v0.6.10)

Boxes stay unticked until the founder signs. Key: **OK** = evidence recorded in IMPLEMENTATION.md;
**6I** = done on staging, repeat on production in 6I; **ACCEPTED** = founder risk acceptance recorded; **CHECK** = a quick founder check is needed;
**OPEN** = work or a decision is needed; **ACCEPT?** = needs a founder risk acceptance (name + date).

| # | Item | Status | Evidence / what is left |
|---|------|--------|-------------------------|
| 1 | Ubuntu LTS, updates | OK | 24.04.5 LTS (supported to 2029); `unattended-upgrades` and `fail2ban` active. 2026-12-01: 11 pending packages (8 security, no kernel or Docker engine) applied with `apt upgrade`; no reboot required; containers stayed healthy. The 2 phased packages (`openssl`, `libssl3t64` 3.0.13-0ubuntu3.17) installed explicitly; `apt list --upgradable` → 0; new SSH login tested afterwards. |
| 2 | SSH keys only | OK | 6B: `sshd -T` root/password/keyboard-interactive off, `AllowUsers engageadmin`; root and password logins refused from outside. |
| 3 | sudo/docker groups | OK | 2026-12-01: locked `ubuntu` account removed from `sudo` (`gpasswd -d`); `getent group sudo` → `engageadmin` only; `docker` group empty. |
| 4 | UFW + external scan | OK | UFW 22 LIMIT, 80/443 (6B). 6H nmap: only 22, 80, 443 open. |
| 5 | No public container ports (R1) | OK | 6H nmap: 8073/3073/8173/3173/5432 closed; only Caddy publishes 80/443. |
| 6 | fail2ban, time sync | OK | fail2ban sshd jail active (6B). 2026-12-01: `timedatectl` "System clock synchronized: yes", NTP service active. |
| 7 | Snapshot, VNC console | OK | Contabo snapshot taken (6B). 2026-12-01: founder logged in through the Contabo VNC console as `engageadmin` ("VNC tested OK"). |
| 8 | Container hardening (R10) | ACCEPTED | api, worker, web, Caddy: non-root, read-only, `cap_drop: ALL`, no-new-privileges, limits, log rotation (`deploy/compose.yml`, policy check in CI). **Exception:** ClamAV starts as root to drop to its own user, keeps 5 capabilities and a writable filesystem (signature updates); internal network only. **Risk accepted: Dr. Nzube Anthony Anyanwu, 2026-12-01.** |
| 9 | Digest pins, Trivy (R13) | OK | All images pinned by digest; `images.yml` Trivy HIGH/CRITICAL gate (fixed issues) on api and dashboard. |
| 10 | No secrets in layers | OK | Trivy `secret` scanner on each image in `images.yml`; gitleaks on the repository. |
| 11 | Health checks, restart (R11) | OK | Health checks for api, worker, web, ClamAV, Caddy; `unless-stopped`; worker-stop drill recovered. |
| 12 | Separate staging/production | OK | Separate Supabase projects, env files and compose projects (`engage-staging`, `engage-prod`) under `/opt/zuvoora-engage/{staging,production}`; production deployed 2026-12-02. |
| 13 | Full (strict), Origin CA, AOP | OK | Guide 8.x; 6H: direct origin TLS refused (Authenticated Origin Pulls), http → 301. |
| 14 | TLS 1.2, HSTS, grade A | OK | TLS 1.0/1.1 refused, TLS 1.2 accepted, HSTS 2 years with includeSubDomains (6H, production 2026-12-02). SSL Labs (2026-12-02): `engage.zuvoora.com` and `api-engage.zuvoora.com` **A+** on every endpoint. |
| 15 | Real visitor IP (R2) | OK | Forged XFF/X-Real-IP/Forwarded ignored; forged CF-Connecting-IP blocked by Cloudflare; API logs the visitor's real address. |
| 16 | Bot challenges, webhooks (R19) | OK | Bot Fight Mode off (8.8); genuine signed Cal.com webhooks applied (9.11). |
| 17 | Access on staging; /docs 404 (R14) | OK | Staging dashboard behind Cloudflare Access (302 without a pass). `/docs`, `/openapi.json`, `/redoc` 404 on staging and production (2026-12-02). Production dashboard is public by design (sign-in, MFA for admins). |
| 18 | CORS | OK | Foreign-origin preflight → 400 on staging and production (2026-12-02); the API refuses non-https or wildcard origins outside dev. |
| 19 | Upload limits, timeouts (R9) | OK | API 10 MB, Caddy 12 MB, Cloudflare 100 MB; AI vision deadline must stay below the 100 s proxy limit (config check). |
| 20 | Secrets storage | OK | Bitwarden + root:600 env files (preflight enforces); gitleaks in CI; CI has no secrets other than `GITHUB_TOKEN`. |
| 21 | Staging ≠ production secrets | OK | `preflight.sh production` → Preflight OK (2026-12-02), which fails if any secret matches staging (compared by hash). |
| 22 | New Supabase keys, legacy JWT off | OK | Production uses `sb_secret_`/`sb_publishable_` (preflight OK, 2026-12-02); legacy JWT-based API keys disabled on the production project (founder, 2026-12-02); Auth signs ES256. |
| 23 | OpenRouter/Resend keys | OK | Separate keys with credit limits (2026-11-27); Resend keys sending-only, domain-restricted. |
| 24 | Encryption keys offline | OK | Backup private key on USB + Bitwarden (6G). `INTEGRATIONS_ENCRYPTION_KEY`: staging kept by the founder; production generated on the server and saved to Bitwarden and the USB stick (2026-12-02). |
| 25 | Rotation tested once | OK | Staging Resend key rotated with the written steps (2026-12-03): new key in use, old key 401. The drill found the production key revoked by mistake; replaced and verified with a real production email. Procedure improved (`PRODUCTION_DEPLOYMENT.md` §5). |
| 26 | APP_ENV=production safety (R8) | OK | `enforce_production_safety` refuses unsafe settings (tested); production started with `APP_ENV=production` and passed its smoke checks (2026-12-02). |
| 27 | Supabase Auth settings | ACCEPTED | Production: sign-ups off, site URL, Resend SMTP, TOTP on, password ≥12 (6.1b). Leaked-password protection is Pro-only (D2). Session time-box/inactivity limits are Pro-only too; refresh tokens rotate. Since v0.6.13 (ADR-047) the dashboard signs people out after 15 minutes without activity (browser timer plus a server-side check). Both need a founder acceptance. **Risk accepted: Dr. Nzube Anthony Anyanwu, 2026-12-01.** |
| 28 | Admin MFA | OK | MFA enforced for platform tools (`aal2`). Production platform admin created and enrolled in two-factor login (founder, 2026-12-02). |
| 29 | AI settings | OK | AI on, cheap pinned models with backups, ZDR, price caps, per-clinic and platform budgets with alerts; evaluation suite (3f) and live evaluation on staging (2026-11-29) recorded. |
| 30 | RLS suite; two-clinic check | OK | pgTAP 462/462 (2026-12-02) on the same 22 migrations production runs (`migration list --linked`: local = remote; `db lint --linked` clean). The production restore drill (2026-12-03) confirmed the restored production schema has RLS on every public table and the same 96 policies as the staging backup. Two-clinic receptionist check on staging → 404 (6H). pgTAP itself was not run against a production copy: it needs test-only roles and fixtures, and the schema is proven identical. |
| 31 | Logs hold no patient content | OK | `deploy/scripts/log-review.sh` over 24 h (2026-12-02): staging and production 0 matches for emails, phone numbers, tokens, keys, tracebacks. Finding fixed in v0.6.11: `httpx` request URLs (Cal.com lookup carried `attendeeEmail=`) no longer logged. API logs hold visitor IPs (privacy notice). |
| 32 | ClamAV fails closed (R16) | OK | Staging detects EICAR; fail-closed covered by integration tests; live check 2026-12-02: scanner stopped → upload refused (503), restarted → accepted. Production uses the same image and `MALWARE_SCAN_REQUIRED=true`. |
| 33 | Retention (R17) | OK* | Automatic deletion built (ADR-045, v0.6.10): conversations with messages and call-backs 12 months after the last activity, appointments 12 months after the appointment, provider events 90 days, audit events 24 months; demo requests 12 months; finished jobs 30 days. Worker runs it hourly. *Periods provisional (D12) until the legal review (R5). |
| 34 | Synthetic data only | OK | Staging holds only made-up clinics and the founder's own test addresses. |
| 35 | Backups substitute (D2) | OK | Nightly encrypted backups of database and files: staging (restore drill passed, 9.16) and production (first backup 2026-12-02, timer enabled). |
| 36 | Off-site backup, write-only | OK | Both environments upload with the write-only, bucket-restricted B2 key; Object Lock 30 days governance; lifecycle deletes after 31 days. |
| 37 | Restore drill, RTO/RPO | OK | Staging drill passed with timings (9.16). Production drill passed 2026-12-03: nightly backup restored and verified in 74 s (71 tables, row counts identical, RLS and policies present). RPO ≤ 24 h; RTO far inside the 4-hour target. |
| 38 | Uptime monitors | OK | Staging API and worker monitors; DOWN/UP emails received in drills. Production API, worker and dashboard monitors added and green (founder, 2026-12-02). |
| 39 | Alerts (R12) | ACCEPTED | Tested: stale worker, DB down, dead jobs, missing backup (tests), AI budget (tests), disk (tests). **No memory or per-container alert** beyond api/worker health; 6 cores/11 GB with limits per container. Accept, or add later. **Risk accepted: Dr. Nzube Anthony Anyanwu, 2026-12-01.** |
| 40 | CI green on release | OK | CI green on the v0.6.10 release commit `80bb41a`; images workflow success. Semgrep, gitleaks, Trivy fs + image, pip-audit, npm audit in CI. |
| 41 | Branch protection, 2FA | OK | 2FA on all accounts (2026-11-27). 2026-12-01: `main` protected (force-push and deletion blocked, admins included); GitHub API `protected: true`. |
| 42 | Manual deploy, CI without server credentials | OK | `deploy.sh` run by the founder on the server; no SSH or server secrets in any workflow. |
| 43 | ZAP baseline | OK | 6H: baseline (site, frame, dashboard) and active API scan, 0 FAIL; fixes shipped; acceptances recorded. |
| 44 | Malicious uploads | OK | Active-content PDF, macro Word file, zip bomb refused in the dashboard; EICAR detected by staging ClamAV (Windows Defender blocked the file itself from the browser). |
| 45 | Webhook replay; Calendly live | OK | Bad/missing signatures → 401 on staging; replay protection unit-tested. Calendly hidden for the pilot (founder, 2026-12-01): `CALENDLY_ENABLED` off by default, the API refuses new Calendly connections (`provider_unavailable`), the dashboard and website offer Cal.com only. |
| 46 | Failure drills | OK | Worker stop, DB unreachable, AI unreachable, Resend 401: alerts fired and the service recovered (fail-fast fix in v0.6.8). |
| 47–51 | Legal and operations | ACCEPTED / DONE | **Signed by the founder, 2026-12-05** (risk acceptance for the deferred legal review; see the status above). Drafts ready (2026-12-03): privacy notice, patient notice template, terms and DPA in `docs/legal/`; incident runbook `docs/operations/INCIDENT_RESPONSE.md` and support procedure `docs/operations/SUPPORT_PROCEDURE.md`. Since then: pilot pack with a Pilot Agreement that includes the data-protection schedule (`docs/legal/pilot/`, 2026-12-04); support, privacy and security addresses on `engage.zuvoora.com` working (2026-12-05); privacy notices published (v0.6.17, ADR-048). The Bitwarden "Engage incident contacts" note was created by the founder on 2026-12-05 and a deputy chosen (named only in the note; clinic lines added as each signs). The founder's decision on real data for signed pilot clinics (D6 amended) and second go-ahead were given on 2026-12-05. Open after the pilot starts: the lawyer's review at the first trigger. |

## Server (VPS)
- [x] Ubuntu LTS is supported, with no pending security updates; unattended security upgrades are on.
- [x] SSH works with keys only; root login and password login are off; named admin users only.
- [x] The sudo and docker groups contain only named administrators. Docker group membership is equivalent to root (R6).
- [x] UFW allows only 22, 80, 443 and the documented ZUVOORA ports. An external scan confirms nothing else is reachable.
- [x] No Engage container publishes a port on a public interface (R1). Checked with `docker ps` and an external scan of 8073, 3073, 8173 and 3173.
- [x] fail2ban is active for SSH. Time sync is on.
- [x] A snapshot or rebuild procedure exists, and VNC console access has been tested.

## Containers
- [x] Every container runs as non-root, with `read_only` root filesystem, `cap_drop: ALL`, `no-new-privileges`, `pids_limit`, memory and CPU limits, and log rotation (R10). *Risk accepted (ClamAV exception): Dr. Nzube Anthony Anyanwu, 2026-12-01.*
- [x] Base images are pinned by digest. The Trivy image scan has no unfixed HIGH or CRITICAL findings, or each one is risk-accepted (R13).
- [x] No secrets in image layers (`docker history`; Trivy secret scan).
- [x] Health checks exist for api, web and worker. Restart policy is `unless-stopped` (R11).
- [x] Staging and production use separate Compose projects, networks, env files and Supabase projects.

## Network, TLS and edge
- [x] Cloudflare SSL is Full (strict), with an Origin CA certificate and Authenticated Origin Pulls. Direct requests to the server IP are refused.
- [x] Minimum TLS 1.2. HSTS is set on the dashboard and API. A TLS scan grades A.
- [x] The visitor IP is correct: rate limits are per visitor, and a forged `X-Forwarded-For` is ignored. Tested from two IPs (R2).
- [x] Webhook and widget paths are exempt from bot challenges, and a real webhook delivery succeeds (R19).
- [x] The staging dashboard is behind Cloudflare Access. `/docs` and `/openapi.json` return 404 on staging and production (R14).
- [x] CORS allows only the dashboard origin in each environment.
- [x] Upload size limits are aligned across Cloudflare, the proxy (12 MB) and the API (10 MB). Long document reads finish within the proxy timeout (R9).

## Secrets
- [x] Every secret is in the password manager and the server env file only (root, mode 600). None is in Git, CI logs, images or chat.
- [x] Staging and production secrets all differ (preflight check).
- [x] The Supabase production project uses the new `sb_secret_` / `sb_publishable_` keys; legacy JWT keys are disabled.
- [x] Separate OpenRouter keys for staging and production, each with a hard credit limit. Resend keys are sending-only and restricted to the domain.
- [x] `INTEGRATIONS_ENCRYPTION_KEY` and the backup private key are stored offline as well.
- [x] A rotation procedure has been tested once on staging.

## Application configuration
- [x] `APP_ENV=production`. The API refuses to start with unsafe settings (R8): resend email, https URLs, `PUBLIC_API_URL` set, no `EMAIL_ALLOWED_RECIPIENTS`, no http widget frames.
- [x] Supabase Auth: *Leaked-password protection and session limits: risk accepted while on the Free plan, Dr. Nzube Anthony Anyanwu, 2026-12-01.*
  - sign-ups disabled;
  - Site URL and redirect URLs set to `https://engage.zuvoora.com` only;
  - custom SMTP through Resend (R4);
  - TOTP MFA enabled;
  - leaked-password protection on (Pro only; risk accepted while on Free, D2);
  - sensible session limits.
- [x] Platform admins have MFA enabled. Clinic owners are encouraged to use MFA.
- [x] AI settings are deliberate (on or off, budgets, price caps). Live evaluation results are recorded.

## Data protection
- [x] The pgTAP tenancy and RLS suite passes against a scratch copy of the production schema. Spot checks on staging with two clinics pass.
- [x] Logs contain no patient message content, contact details or tokens (sampled review).
- [x] Upload virus scanning (ClamAV) is active in staging and production and fails closed. EICAR is rejected, and a stopped scanner refuses uploads (R16, D5).
- [x] The retention schedule is decided and implemented, or a dated plan is accepted (R17).
- [x] Only synthetic data in staging.

## Backups, monitoring and recovery
- [x] Supabase daily backups are active on the production project (R3), **or**, while on the Free plan (founder decision D2, 2026-11-24), the nightly encrypted backup and a passed restore drill are the accepted substitute.
- [x] The nightly encrypted off-site backup of the database and stored files runs. The server cannot read or delete backups.
- [x] The restore drill is completed and its timings recorded (RTO and RPO met).
- [x] Uptime monitors are set on both APIs and both dashboards, and an alert has been received in a test. *Staging dashboard not monitored directly (behind Cloudflare Access); its API and worker are.*
- [x] Alerts exist for disk, memory, unhealthy containers, a stale worker heartbeat, dead jobs, a missing backup and the AI budget reached. Each has been tested once (R12). *No memory or per-container alert beyond api/worker health: risk accepted, Dr. Nzube Anthony Anyanwu, 2026-12-01.*

## CI and supply chain
- [x] CI is green on the release commit: tests, Semgrep, gitleaks, Trivy filesystem and image scans, `pip-audit`, `npm audit` (R13).
- [x] Branch protection is on `main`, and 2FA is on every provider account: GitHub, Cloudflare, Contabo, Supabase, Resend, OpenRouter, Cal.com and Calendly.
- [x] Deployment is manual. CI has no server credentials.

## Testing on staging
- [x] The OWASP ZAP baseline scan is reviewed; findings are fixed or accepted.
- [x] Malicious upload samples are rejected: an EICAR test file, a decompression bomb, an active-content PDF.
- [x] Webhook replay and bad signatures are rejected (R20). The Calendly live test has passed. *Calendly not tested live: switched off for the pilot (`CALENDLY_ENABLED`), 2026-12-01.*
- [x] Failure drills pass: worker killed, database unreachable, AI timeout and Resend failure. Alerts fire and the service recovers.

## Legal and operations
- [ ] Privacy notice and terms are reviewed by a qualified professional, published, and linked in the footer and the demo form (R5).
- [ ] The data processing agreement is signed with each pilot clinic. The list of subprocessors is complete: Supabase, Contabo, Cloudflare, OpenRouter and its providers, Resend, Cal.com and Calendly.
- [ ] The incident runbook is reviewed, and contacts are named.
- [ ] Support procedure: contact address, response times and who is on call.
- [ ] The founder's written go-ahead is recorded.

## Sign-off

| Scope | Signed by | Date | Statement |
|---|---|---|---|
| Production with **synthetic data only** (items 1–46) | Dr. Nzube Anthony Anyanwu, founder | 2026-12-03 | "I have read the production security checklist and sign it for production with synthetic data, 2026-12-03." |
| Pilot clinics and real patient data (items 1–51) | — | — | Not yet signed: waits for items 47–51. |
