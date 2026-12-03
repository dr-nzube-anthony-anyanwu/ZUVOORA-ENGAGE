# Phased Implementation Plan

Each phase ends at an exit gate that the founder accepts before the next one starts. Evidence for
every item (commands run and results) is in [IMPLEMENTATION.md](IMPLEMENTATION.md).

| Phase | Focus | Exit gate | Status |
|---|---|---|---|
| 0 | Environment, repository, starter validation | API/web checks pass, no secrets, correct Git remote | ✅ Accepted 2026-11-20 |
| 1 | Auth, tenancy, RBAC, RLS, audit | Cross-tenant and role negative tests pass | ✅ Accepted 2026-11-21 |
| 2 | Clinic onboarding, services, FAQs, domains, knowledge approval | Tenant-safe admin workflows pass | ✅ Accepted 2026-11-21 |
| 3 | Widget, sessions, chat, RAG, human handover (3g: AI reading of scanned documents) | Domain, RAG isolation and AI safety tests pass | ✅ Accepted 2026-11-22 |
| 4 | Cal.com/Calendly, Resend, jobs/reminders | Booking lifecycle, idempotency and reminder tests pass | ✅ Accepted 2026-11-22 |
| 5 | Packages, entitlements, quotas, usage, analytics | Server-side feature gating and cost visibility | ✅ Accepted 2026-11-22 |
| 6 | Security hardening, deployment, monitoring, backup, pilot | Release checklist and pilot approval | ⏳ In progress: 6A–6I complete (production live with synthetic data, checklist signed 2026-12-03); pilot (6J) waits for the legal review |
| 7 | WhatsApp, voice, multi-branch, ZUVOORA Core integration | Separate business case and threat review for each | Not started |

## Phase 0
Verify SSD path; keep existing ZUVOORA separate; check Python 3.12, Node 24 LTS, Git, Docker, Claude Code; create private repo; run tests/lint/typecheck/build and Compose validation.

## Phase 1
Dedicated Supabase project, migrations, Auth, membership, roles, RLS, audit and negative security tests.

## Phase 2
Clinic onboarding, profile, hours, services, FAQs, domain verification, document quarantine/approval/versioning.

## Phase 3
Widget, public domain validation, conversations, OpenRouter gateway, tenant-scoped RAG, handover and AI evaluations.

## Phase 4
Scheduling adapters, booking lifecycle, signed webhooks, Resend, persistent worker and reminders.

## Phase 5
Feature catalogue, entitlements, plans, quotas, usage metering, analytics and upgrade path.

## Phase 6
Production controls, HTTPS, monitoring, backup/restore, incident response, privacy review and pilot.
The detailed plan, stages 6A–6J and the readiness report are in
[PHASE6_DEPLOYMENT_PLAN.md](PHASE6_DEPLOYMENT_PLAN.md).

| Stage | Scope | Status |
|---|---|---|
| 6A | Repository readiness: hardened Compose, Caddy, env templates, preflight/deploy/rollback scripts, CI deployment job | ✅ Accepted 2026-11-25 |
| 6B | VPS hardening: admin user, SSH keys only, UFW, fail2ban, unattended upgrades, Docker | ✅ Accepted 2026-11-25 |
| 6C | Provider accounts and keys: production Supabase, Resend, OpenRouter, Backblaze B2, UptimeRobot, Bitwarden | ✅ Complete 2026-11-27 |
| 6D | Cloudflare: DNS, Origin CA certificate, Full (strict), Authenticated Origin Pulls, Access on staging | ✅ Complete 2026-11-28 |
| 6E | Staging online | ✅ Complete 2026-11-28 |
| 6F | Real services on staging: Cal.com, test clinic website, AI answers and document reading, invitations, password reset | ✅ Complete 2026-11-29 |
| 6G | Encrypted off-site backups, restore drill, operations alerts, uptime monitors (staging) | ✅ Complete 2026-12-01 |
| 6H | Security testing: external scans, ZAP, malicious uploads, failure drills, tenant isolation; checklist evidence review | ✅ Complete 2026-12-01 |
| 6I | Production deployment (synthetic data only) and final production checks | ✅ Complete 2026-12-03: live since 2026-12-02 (now v0.6.11); restore and rotation drills passed; checklist signed for synthetic data |
| 6J | Pilot onboarding of three clinics, one at a time | Next. Waits for reviewed legal documents, DPAs, incident contacts, support procedure and a second sign-off (checklist items 47–51) |

## Phase 7
Optional channels and deeper ecosystem integrations only after pilot evidence.
