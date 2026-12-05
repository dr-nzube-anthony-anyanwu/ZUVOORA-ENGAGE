# Claude Code Project Instructions

Read `prompts/MASTER_BUILDER_PROMPT.md` and the current phase prompt before making changes.

Current phase: **Phase 6 — Hardening, deployment and pilot** (`prompts/phases/PHASE_6_HARDENING_DEPLOYMENT_PILOT.md`), stages 6A–6I complete (production live since 2026-12-02, security checklist signed for synthetic data on 2026-12-03); both environments on `v0.6.18` (2026-12-05); next is **6J — pilot clinics** (free two-month pilot, Abuja, pilot pack in `docs/legal/pilot/`), cleared on 2026-12-05 (decision D6 amended, checklist items 47–51 signed). Phases 0–5 are accepted. Staging and production both run on the Contabo VPS. Production may hold real data only for pilot clinics that have signed the Pilot Agreement: at most three, one at a time, administrative use only; a lawyer reviews at the first trigger in `docs/legal/pilot/FOUNDER_RISK_SUMMARY.md`. Staging and all tests keep synthetic data only. Current state and evidence: `docs/operations/IMPLEMENTATION.md`; founder steps: `docs/operations/PHASE6_FOUNDER_GUIDE.md`; go / no-go: `docs/security/PRODUCTION_SECURITY_CHECKLIST.md`.

Production changes (database migrations, deployments, provider settings) need the founder's explicit approval for each release. Never write the founder's personal email address, the server IP or the VNC address into the repository: it is public.

Inspect before editing. Do not overwrite files, initialise Git, change remotes, connect production providers, deploy, or perform destructive operations without checking and obtaining approval. Never print secret values. Do not use real patient data. Work phase-by-phase, run actual tests, and report exact commands and outcomes. Never claim a test or scan passed unless it was executed.
