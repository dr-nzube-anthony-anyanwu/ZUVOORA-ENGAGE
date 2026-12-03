# Incident Response Runbook

> **DRAFT for the founder's completion and the lawyer's review** (checklist item 49). Prepared
> 2026-12-03. The notification duties in §6 must be confirmed by a lawyer before the first real
> clinic. This repository is public: **no phone number, personal email address, server IP or
> secret may be written here.** Real contact details live only in the Bitwarden secure note
> "Engage incident contacts" (template in §2).

An *incident* is anything that threatens the confidentiality, integrity or availability of
ZUVOORA Engage or the personal data it holds: a breach or suspected breach, a leaked secret, a
compromised account or server, an outage, a serious bug, or the assistant misbehaving.

## 1. Roles

ZubeVision is small, so one person may hold several roles. Write the names in the Bitwarden note.

| Role | Who | Responsibilities |
|---|---|---|
| **Incident lead** | The founder (Dr. Nzube Anthony Anyanwu) | Decides, coordinates, communicates with clinics, keeps the incident record |
| **Deputy** | [[A trusted person who can act if the founder is unreachable; at least read access to the runbook and the Contabo, Cloudflare and Supabase accounts]] | Contains (suspend, rotate, stop) when the lead is unreachable for more than 1 hour |
| **Technical responder** | The founder, with Claude Code as an assistant | Diagnosis, containment, fixes, evidence |
| **Privacy / legal adviser** | [[Lawyer or Data Protection Officer]] | Whether and how to notify the NDPC, clinics and patients |
| **Clinic contact** | Each clinic's owner (named in its order form) | Receives notices about its data; the clinic is the controller for its patients |

## 2. Contact sheet (kept in Bitwarden, never here)

Create a Bitwarden **secure note** called **"Engage incident contacts"** with this content, and
keep a printed copy somewhere safe at home (useful if the laptop is lost):

```text
INCIDENT LEAD      name, mobile, WhatsApp, personal email
DEPUTY             name, mobile, email
PRIVACY / LEGAL    name, firm, mobile, email, hours
NDPC               official website, breach-notification portal or email, phone (from the NDPC website)
PILOT CLINICS      clinic name — owner name, mobile, email (one line per clinic)
PROVIDERS          where to open a support ticket (all through the provider's dashboard):
                   Contabo (server, VNC), Cloudflare, Supabase (both projects), Resend,
                   OpenRouter, Backblaze, GitHub, Cal.com, UptimeRobot
ACCOUNTS           which Bitwarden entries hold the logins for each provider (names only)
```

Review the sheet every 3 months and whenever a clinic joins or leaves.

## 3. Severity

| Level | Examples | Start within | Clinic informed |
|---|---|---|---|
| **SEV-1 Critical** | Personal data exposed or likely exposed; a clinic sees another clinic's data; server or admin account compromised; a production secret leaked publicly | **Immediately** (any time) | Within 24 hours of awareness (DPA §7) |
| **SEV-2 High** | Production down for more than 30 minutes; bookings or confirmations failing; backups failing for more than 1 night; the assistant gives unsafe answers | Within 1 hour (any time) | Same day if their service is affected |
| **SEV-3 Medium** | One feature degraded (for example AI answers off, an email delayed), a staging problem, a suspected but unconfirmed issue | Within 1 business day | If it affects them |
| **SEV-4 Low** | Cosmetic issue, a question | Normal support (SUPPORT_PROCEDURE.md) | — |

When unsure, choose the **higher** level. A level can be lowered once the facts are known.

## 4. How incidents are noticed

- UptimeRobot emails (API, worker, dashboard down).
- The daily operations alert email (`ops_check`: backup missing or shrunk, disk nearly full, dead
  jobs, email allowance, AI budget).
- A clinic, patient or security researcher reports something (support channels).
- Provider notices (Supabase, Cloudflare, Contabo, Resend, OpenRouter, Backblaze, GitHub
  security alerts, Dependabot).
- Security log lines (`security_event=`), audit events, failed CI security scans.

## 5. The first hour (any incident)

1. **Open an incident record** (§8): time noticed, who noticed, what is known. Keep adding to it
   with times.
2. **Set the severity** (§3).
3. **Contain** (pick what fits; details in §7):
   - suspend an affected clinic (platform console) or stop the service
     (`sudo docker compose -p engage-prod stop api worker`, or turn the widget off);
   - rotate any secret that may be exposed (`PRODUCTION_DEPLOYMENT.md` §5);
   - block an abusive source at Cloudflare (Security → WAF → a block rule);
   - switch AI off (`AI_ENABLED=false`, `deploy.sh production --current`).
4. **Preserve evidence before changing more.** Save the logs to a dated file on the server
   (`sudo docker compose -p engage-prod logs --no-color > /root/incident-YYYYMMDD-logs.txt`;
   the file stays on the server, root only), note the audit events and the provider logs. Take a
   Contabo snapshot if the server may be compromised. Do not delete or "clean up" anything yet.
5. **Assess:** which clinics, which data (patients' messages, contact details, appointments?),
   how many people, since when, and whether it is still happening.
6. **SEV-1 or SEV-2:** call the deputy and, for possible personal-data exposure, the privacy
   adviser. Start the notification clock (§6).

## 6. Notifying (personal data breaches)

*[[Lawyer to confirm every point below against the Nigeria Data Protection Act 2023 (s. 40) and
the NDPC's General Application and Implementation Directive.]]*

| Who | When | How | Who decides |
|---|---|---|---|
| **Affected clinic(s)** (the controllers) | Without undue delay, **within 24 hours** of ZubeVision becoming aware (DPA §7) | Phone call to the owner, then email with the written facts | Incident lead |
| **NDPC** | The clinic, as controller, notifies within **72 hours** of becoming aware where the breach is likely to risk people's rights; ZubeVision supplies the facts and helps. For ZubeVision's own data (staff accounts, demo requests), ZubeVision notifies | NDPC portal or email (contact sheet) | Clinic / incident lead, with the privacy adviser |
| **Affected people** (patients, staff) | Without undue delay when the risk to them is high, in plain language | By the clinic for its patients; by ZubeVision for its own users | Clinic / incident lead, with the privacy adviser |

**What the notice to a clinic contains:** what happened and when; what data and roughly how many
people; likely consequences; what has been done and what will be done; what the clinic should do;
a contact person. Send what is known within 24 hours and update as more is learned; do not wait for
every fact.

Keep a copy of every notice in the incident record.

## 7. Playbooks

**Suspected data breach** — `ROLLBACK_AND_RECOVERY.md` §6 (contain, preserve, assess, inform),
then §6 above. A clinic seeing another clinic's data is SEV-1: suspend both clinics' chat, keep the
evidence, and test isolation (pgTAP and a two-clinic check) before reopening.

**Leaked secret** — rotate it now (`PRODUCTION_DEPLOYMENT.md` §5, including checking that every
environment still works and that the old value is dead); check the provider's logs for misuse in
the period it was exposed. A Supabase secret key or database password is SEV-1 until proven
unused. Never paste a secret into chat, a ticket or this repository.

**Outage** — check UptimeRobot, `sudo docker compose -p engage-prod ps`, the provider status pages
(Supabase, Cloudflare, Contabo). Roll back a bad release (`ROLLBACK_AND_RECOVERY.md` §2). Tell
affected clinics if it lasts more than 30 minutes.

**Server compromised or locked out** — Contabo snapshot first (evidence), then use the **VNC
console** (it works without SSH). Rebuild a clean server rather than "cleaning" a compromised one
(`ROLLBACK_AND_RECOVERY.md` §5), rotate **every** secret, and restore from backup if data was
altered.

**Admin or clinic account compromised** — suspend the clinic or revoke the membership, reset the
password and two-factor login (Supabase dashboard), review the audit events for what the account
did.

**The assistant gives unsafe or wrong answers** — SEV-2. Switch AI answers off for everyone
(`AI_ENABLED=false`) or the clinic's chat off (widget setting) while investigating. Keep the
conversation as evidence (the clinic's inbox shows the reason for each answer). Fix the clinic's
content or the safety rules, add a test case to the evaluation set, then switch back on.

**Email misuse or bounces** — check the Resend dashboard; rotate the key if sending was not ours.

**Lost laptop or USB stick** — rotate the secrets that were stored on it; the backup private key on
a lost USB stick means generating a new backup key pair (ADR-044) and treating old backups as
exposed if the stick was not encrypted.

## 8. Incident record

Keep one record per incident in a private place (a Bitwarden secure note or a private document,
**not** this repository; no patient content in it):

```text
ID / title          INC-YYYY-NN  short title
Severity            SEV-n (and changes, with times)
Timeline            noticed / contained / resolved, with times (WAT)
What happened       facts only
Data and people     categories, clinics, approximate numbers
Actions             containment, fixes, rotations
Notifications       who, when, how (copies attached)
Root cause          once known
Follow-ups          tests, code or process changes, owner and date
```

## 9. After the incident

Within 5 business days of resolution: a short post-incident review (what happened, why, what
worked, what will change), the follow-up tasks recorded in `IMPLEMENTATION.md` (without personal
data), a regression test where possible, and an independent retest for security incidents.

## 10. Practice

Once a year, and after any big change, rehearse one scenario on **staging** (for example "a secret
leaked" or "the server is lost"), as was done for the rotation and restore drills in stage 6I.
