# Claude Code Project Instructions

Read `prompts/MASTER_BUILDER_PROMPT.md` and the current phase prompt before making changes.

Current phase: **Phase 6 — Hardening, deployment and pilot** (`prompts/phases/PHASE_6_HARDENING_DEPLOYMENT_PILOT.md`), stages 6A–6I complete (production live since 2026-12-02, security checklist signed for synthetic data on 2026-12-03); both environments on `v0.6.17` (2026-12-05); next is **6J — pilot clinics** (free two-month pilot, Abuja, pilot pack in `docs/legal/pilot/`), which waits for the founder's D6 decision and second sign-off (checklist items 47–51). Phases 0–5 are accepted. Staging and production both run on the Contabo VPS; production holds synthetic data only until the founder amends decision D6 (planned: real data only for pilot clinics with a signed Pilot Agreement, at most three). Current state and evidence: `docs/operations/IMPLEMENTATION.md`; founder steps: `docs/operations/PHASE6_FOUNDER_GUIDE.md`; go / no-go: `docs/security/PRODUCTION_SECURITY_CHECKLIST.md`.

Production changes (database migrations, deployments, provider settings) need the founder's explicit approval for each release. Never write the founder's personal email address, the server IP or the VNC address into the repository: it is public.

Inspect before editing. Do not overwrite files, initialise Git, change remotes, connect production providers, deploy, or perform destructive operations without checking and obtaining approval. Never print secret values. Do not use real patient data. Work phase-by-phase, run actual tests, and report exact commands and outcomes. Never claim a test or scan passed unless it was executed.
