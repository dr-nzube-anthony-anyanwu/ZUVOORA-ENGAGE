# ZUVOORA Engage Data Processing Agreement

> **DRAFT, NOT LEGAL ADVICE. Not in force.** Prepared 2026-12-03 for review by a qualified lawyer.
> Placeholders: `[[...]]`. Notes for the lawyer are in *italics*. The annexes describe the system as
> it is actually built and deployed (verified 2026-12-03); keep them in step with the system.

**Between:** [[CLINIC LEGAL NAME]], [[address]] (the **Controller**, "the Clinic")
**and:** ZubeVision Technologies Ltd., RC [[RC NUMBER]], [[REGISTERED ADDRESS]] (the **Processor**,
"ZubeVision").

This agreement forms part of the ZUVOORA Engage Clinic Subscription Terms ("the Terms"). It applies
to personal data that ZubeVision processes on the Clinic's behalf when providing ZUVOORA Engage
("Clinic Personal Data"). Words such as *personal data*, *processing*, *controller*, *processor*
and *personal data breach* have the meaning given in the **Nigeria Data Protection Act 2023**
(NDPA). [[Lawyer: add the NDPC General Application and Implementation Directive (GAID) 2025 or
other instruments as appropriate.]]

## 1. Instructions

1.1 ZubeVision processes Clinic Personal Data only to provide the Service as described in the
Terms and in Annex 1, and on the Clinic's other documented instructions, including those given
through the Service's settings. If a law requires other processing, ZubeVision will tell the Clinic
first unless the law forbids it.

1.2 ZubeVision will tell the Clinic if it believes an instruction breaks the NDPA.

1.3 ZubeVision will not sell Clinic Personal Data, use it for its own purposes (including
marketing or advertising), or allow it to be used to train AI models.

## 2. Confidentiality

Everyone at ZubeVision who can access Clinic Personal Data is bound by confidentiality and has
access only to the extent needed to provide, secure or support the Service.

## 3. Security

ZubeVision implements the technical and organisational measures in **Annex 2** and keeps them at
least at that level. It may improve them without notice.

## 4. Subprocessors

4.1 The Clinic authorises the subprocessors in **Annex 3**. ZubeVision imposes data-protection
obligations on each subprocessor at least as protective as this agreement, and remains responsible
for them.

4.2 ZubeVision will give at least [[30]] days' notice of a new or replacement subprocessor, by
email and on [[SUBPROCESSOR PAGE URL]]. The Clinic may object on reasonable data-protection grounds;
if the parties cannot resolve the objection, the Clinic may end the affected part of the Service
without penalty.

4.3 Services the Clinic connects with its own account (such as its calendar provider) are the
Clinic's own providers, not ZubeVision's subprocessors.

## 5. International transfers

Clinic Personal Data is processed outside Nigeria at the locations in Annex 3 (mainly the European
Union; some United States providers). [[Lawyer: transfer basis under Part VIII of the NDPA for each
destination, and any contractual clauses to attach.]]

## 6. Helping the Clinic

6.1 **Data subject requests.** ZubeVision will pass on to the Clinic any request it receives from a
patient, and will help the Clinic answer requests to access, correct, delete, restrict or port
Clinic Personal Data, using the Service's features where possible and otherwise on request within
[[10 business days]].

6.2 ZubeVision will provide reasonable help with data protection impact assessments, consultation
with the regulator and the Clinic's other NDPA obligations, using the information in this agreement
and its annexes.

## 7. Personal data breaches

7.1 ZubeVision will notify the Clinic **without undue delay and within [[24]] hours** after
becoming aware of a personal data breach affecting Clinic Personal Data, with what is known at the
time (nature, categories and approximate numbers affected, likely consequences, measures taken or
proposed, and a contact), and will update the Clinic as more becomes known.

7.2 ZubeVision will take reasonable steps to contain the breach and reduce its effects, and will
help the Clinic meet its own duty to notify the NDPC within 72 hours and, where required, the
people affected. [[Lawyer: confirm NDPA s.40 timelines.]]

## 8. Deletion and return

8.1 Clinic Personal Data is deleted automatically at the end of the retention periods in
**Annex 4**.

8.2 When the Terms end, ZubeVision will, at the Clinic's choice made within [[30]] days, return
Clinic Personal Data in a common format and then delete it from the live system within [[30]]
days; copies in encrypted backups expire within 31 days. This does not apply to data the law
requires ZubeVision to keep. *[[Engineering: export is manual today; automatic deletion of a
clinic's stored files when the clinic is deleted is still to be built before real clinics.]]*

## 9. Records and audits

ZubeVision will make available the information needed to show compliance with this agreement,
including a summary of its security testing and its production security checklist. The Clinic may,
on [[30]] days' notice and no more than once a year (or after a breach), audit compliance through
written questions or an independent auditor bound by confidentiality, at its own cost.

## 10. Liability and term

Liability under this agreement is subject to the Terms [[lawyer: or a separate cap for data
protection]]. This agreement lasts as long as ZubeVision processes Clinic Personal Data.

**Signed for the Clinic:** [[name, title, date]] — **Signed for ZubeVision:** [[name, title, date]]

---

## Annex 1 — Details of the processing

| | |
|---|---|
| **Subject matter** | Providing ZUVOORA Engage: a website chat assistant, appointment booking, call-back requests and a staff dashboard for the Clinic |
| **Duration** | The term of the Terms, plus the retention periods in Annex 4 |
| **Nature and purposes** | Storing and displaying chat conversations to the Clinic's staff; answering patients' administrative questions from the Clinic's approved information (including by an AI model); recording call-back requests and alerting the Clinic; creating appointments in the Clinic's calendar and sending confirmations, reminders and cancellation notices; protecting the Service against abuse; backups; deleting data when its retention period ends |
| **Data subjects** | People who use the chat on the Clinic's website (patients, prospective patients, their relatives or carers) |
| **Categories of personal data** | Chat messages and their time; name, phone number, email address and note given for a call-back; name, email address, optional phone number, time zone, appointment type and time given for a booking; technical data (IP address in transient server logs; rate-limit counters stored only as keyed hashes for 2 days) |
| **Special categories** | Not requested. Patients are asked not to include medical details, but they may volunteer health information in chat messages; such messages are handled like all chat data and deleted on the same schedule |
| **Not processed** | Patient files (patients cannot upload anything), payment data, clinical records |
| **AI processing** | For answers that need it: the visitor's question, at most the last 6 chat turns and the Clinic's published information are sent through OpenRouter to a pinned model, only to providers with zero data retention that do not collect or train on the data, with a price cap. Call-back and booking form details are never sent. Emergency and medical-advice rules run before any model |

## Annex 2 — Technical and organisational security measures

**Access and isolation**
- Every clinic's data is isolated by PostgreSQL row-level security on every clinic table, enforced
  under restricted database roles, *and* checked by the API on every request; tested automatically
  (462 database tests, including cross-clinic denial) and by a live two-clinic check.
- Staff sign in through Supabase Auth with strong passwords; invitation only (no self sign-up);
  two-factor authentication is required for ZubeVision administrators and recommended for clinic
  owners and administrators; roles: owner, admin, receptionist, viewer.
- Append-only audit log of privileged actions.

**Encryption**
- In transit: TLS 1.2 or newer everywhere (HSTS; SSL Labs grade A+); Cloudflare to server with
  strict certificate checks and client-certificate authentication.
- At rest: database and storage encryption by the hosting provider; clinics' calendar credentials
  additionally encrypted with AES-256-GCM; backups encrypted on the server with a public key before
  upload, readable only with ZubeVision's offline private key.

**Infrastructure**
- Hardened Ubuntu LTS server: SSH keys only, firewall open only on 22/80/443, fail2ban, automatic
  security updates; containers run as non-root with read-only filesystems, no added privileges and
  resource limits; no container is exposed directly to the internet.
- Separate staging and production environments, databases and secrets.
- Images and dependencies pinned and scanned (Trivy, Semgrep, gitleaks, dependency audits) on every
  change; releases deployed manually after automated checks.

**Application**
- Uploaded files (clinic documents only) are virus-scanned before processing, refused if the
  scanner is unavailable, and parsed in an isolated process.
- Strict input validation; the chat only loads on the Clinic's verified domains; rate limits on
  every public endpoint; signed and replay-protected webhooks.
- Logs contain no chat text, no contact details and no secrets; checked by a log review tool.

**Resilience and testing**
- Nightly encrypted off-site backups of the database and stored files, kept 30 days; restore
  drills (production drill passed 2026-12-03; recovery point ≤ 24 hours, recovery time target
  4 hours).
- Uptime monitoring and alerts for failed jobs, missing backups, disk space, worker health and AI
  budget.
- Security testing before launch: external scans, OWASP ZAP, malicious-upload tests, failure
  drills and a secret-rotation drill.

**Organisation**
- Secrets in a password manager and root-only server files; access limited to named administrators.
- [[Staff confidentiality undertakings; security training; incident response runbook with named
  contacts; independent security assessment — to be completed before real clinics.]]

## Annex 3 — Subprocessors

| Subprocessor | Service | Data | Location |
|---|---|---|---|
| Supabase, Inc. | Database, sign-in, file storage | All Clinic Personal Data | AWS Europe (Ireland, `eu-west-1`) |
| Contabo GmbH | Servers running the application | All Clinic Personal Data in transit and in processing | European Union [[confirm data centre]] |
| Cloudflare, Inc. | Network proxy, encryption in transit, DNS, attack protection | All traffic (including IP addresses) | Global network; US company |
| Resend [[legal entity]] | Sending confirmation, reminder and alert emails | Recipient email address, name, appointment details | US company; EU sending region (`eu-west-1`) |
| OpenRouter, Inc. | Routing AI requests to model providers with zero data retention | Chat question and recent turns; clinic information | United States; model providers vary by request [[list current providers]] |
| Backblaze, Inc. | Storage of encrypted backups | Encrypted backups (unreadable without ZubeVision's offline key) | United States |

*Not subprocessors (no Clinic Personal Data): UptimeRobot (checks public health addresses only),
GitHub (source code), the password manager (ZubeVision's own secrets).*

## Annex 4 — Retention periods

Deletion is automatic and runs every hour (ADR-045). [[Lawyer: confirm the periods.]]

| Data | Retention |
|---|---|
| Chat conversations, their messages and call-back requests | 12 months after the last activity |
| Appointments (attendee name, email, phone) | 12 months after the later of the appointment time and its last update |
| Calendar webhook deduplication records | 90 days |
| Audit events | 24 months |
| Rate-limit counters (keyed hashes of IP addresses) | 2 days |
| Server and proxy logs (no chat text or contact details) | Rotated automatically by size (application: 3 × 10 MB per service, also cleared at each release; proxy: 5 × 10 MB) |
| Queued email jobs (once finished) | 30 days |
| Encrypted backups | 30 days (31 days at most) |
