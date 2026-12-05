# Legal documents: drafts for review

> **DRAFT, NOT LEGAL ADVICE.** These documents were prepared on 2026-12-03 from the system as it
> is actually built (code, database, deployment), to shorten a qualified lawyer's review. They are
> not reviewed, not in force, and must not be published or signed until a lawyer qualified in
> Nigerian data protection and commercial law has reviewed and approved them (finding R5, decision
> D6). Nothing here is a certification or a statement of legal compliance.

## The documents

| Document | Who it is for | Role of ZubeVision |
|---|---|---|
| [PRIVACY_NOTICE.md](PRIVACY_NOTICE.md) | Visitors to the ZUVOORA Engage website, people who request a demo, clinic staff who use the dashboard | Controller |
| [PATIENT_PRIVACY_NOTICE_TEMPLATE.md](PATIENT_PRIVACY_NOTICE_TEMPLATE.md) | Patients who use a clinic's website chat. Each clinic adapts and publishes it, and the widget links to it | Processor (the clinic is the controller) |
| [TERMS_OF_SERVICE.md](TERMS_OF_SERVICE.md) | Clinics that subscribe, including the pilot schedule | Service provider |
| [DATA_PROCESSING_AGREEMENT.md](DATA_PROCESSING_AGREEMENT.md) | Signed with each clinic; annexes list the processing, security measures, subprocessors and retention periods | Processor |

Placeholders are written as `[[LIKE THIS]]` and must be filled in before review is finished.

## Pilot pack (for the first Abuja clinics, signed before going live)

Plain-English documents built from these drafts for the free two-month pilot, in
[`pilot/`](pilot/): `PILOT_AGREEMENT.md` (with the data-protection, subprocessor and retention
schedules), `PATIENT_PRIVACY_NOTICE.md`, `CLINIC_ONE_PAGER.md`, `PILOT_INTEREST_FORM.md`,
`ONBOARDING_CHECKLIST.md` and `FOUNDER_RISK_SUMMARY.md`. They are generated as branded Word and PDF
files outside the repository (`D:\technologies\engage-pilot-pack`), where the company's RC number
is filled in from a private file; the RC number is never written into this public repository.
They are not legal advice either; the risk summary lists what a lawyer should check and when.

## Facts the drafts rely on (all verified in the system on 2026-12-03)

- **Market:** eye clinics in Nigeria, starting with a pilot in **Abuja (FCT)**, where the founder is
  based. Law assumed: Nigeria Data Protection Act
  2023 (NDPA) and Nigeria Data Protection Commission (NDPC) guidance.
- **Where data is held:** database, sign-in and file storage at Supabase in the EU (Ireland,
  `eu-west-1`); application servers at Contabo in the EU; encrypted backups at Backblaze in the US.
  **All of this is outside Nigeria** (see question 3).
- **What patients give:** chat messages; for a call-back, name, phone and/or email and a note; for
  a booking, name, email, optional phone and time zone. Patients cannot upload files. The widget
  asks people not to include medical details and stores nothing in the visitor's browser.
- **AI:** the visitor's question, up to the last 6 turns of the conversation and the clinic's
  published information go to an AI model through OpenRouter, only to providers with zero data
  retention that do not train on the data. Emergency and medical-advice rules run before any model.
- **Retention:** automatic deletion is built (ADR-045): conversations and call-backs 12 months
  after the last activity, appointments 12 months after the appointment, demo requests 12 months,
  provider events 90 days, audit events 24 months; backups 31 days; server logs rotate and hold no
  message text.
- **Security:** see Annex 2 of the DPA; evidence in `docs/security/PRODUCTION_SECURITY_CHECKLIST.md`.

## Questions for the lawyer

1. **Roles.** Is the clinic the controller and ZubeVision the processor for patient data, and
   ZubeVision the controller for website, demo-request and staff-account data? Should Cal.com
   (connected by the clinic with its own account) be treated as the clinic's own provider rather
   than a ZubeVision subprocessor, as drafted?
2. **Lawful basis and consent.** The drafts use legitimate interests / performance of a contract
   for answering questions and booking, and consent (a required tick box) for call-backs and
   bookings. Is that right under the NDPA? Chat messages may contain health information that a
   patient volunteers despite the warning: is the warning plus prompt deletion enough, or is
   explicit consent needed before chatting?
3. **Transfers outside Nigeria.** Data is processed in the EU (Ireland, Germany) and the US
   (Backblaze, Cloudflare, OpenRouter and model providers, Resend). What transfer mechanism and
   wording does the NDPA require (adequacy, contractual safeguards, consent)? Is the EU an
   acceptable destination, and what is needed for the US providers?
4. **Registration and filings.** Does ZubeVision (and does each clinic) need to register with the
   NDPC as a data controller or processor "of major importance", file an audit or appoint a Data
   Protection Officer? What are the thresholds?
5. **Retention periods.** Are 12 months (conversations, call-backs, appointments), 24 months
   (audit) and 90 days (provider events) appropriate? Do clinics have medical-records duties that
   conflict (the system holds administrative records only, not clinical records)?
6. **Breach notification.** Confirm the timelines drafted (processor tells the clinic within 24
   hours of becoming aware; the clinic notifies the NDPC within 72 hours where required).
7. **Liability.** Are the liability cap and exclusions in the terms enforceable and sensible for
   a pilot with free or low fees?
8. **AI disclosures.** Is the wording about the automated assistant and its limits sufficient?
9. **Children.** Patients may be minors (or parents writing about children). Is any extra wording
   or control needed?
10. **Company details.** Registered name, RC number, registered address, privacy contact.
11. **Jurisdiction.** The founder is in Abuja and the pilot clinics are expected to be there: are
    the courts of the Federal Capital Territory (or arbitration seated in Abuja) the right choice?
12. **Incident runbook.** Review the notification steps in
    `docs/operations/INCIDENT_RESPONSE.md` §6.

## After the lawyer approves: changes to make in the product

These are small and are made only after the texts are final:

- Done early for the pilot (v0.6.17, 2026-12-05, ADR-048): ZubeVision's privacy notice at
  `/privacy` (footer and demo-request consent box) and each clinic's patient notice served by
  Engage at `/widget/v1/privacy?key=…`, linked from the chat ("Privacy") and the consent boxes, with
  the text of `pilot/PATIENT_PRIVACY_NOTICE.md`. After the review: update both texts to the
  lawyer's version, and publish the terms (`/terms`) when clinics start paying.
- Adjust the consent wording in the widget's call-back and booking forms if the lawyer changes it.
- If the retention periods change, a new migration replaces `app_private.purge_expired_data()`.
- Fill in checklist items 47–51 and the founder's second sign-off before the first real clinic.

Built since the drafts were written (2026-12-03, ADR-046): closing a clinic, a complete data export
(records plus uploaded files) and automatic deletion of the clinic with its stored files 30 days
after closing (or sooner on request), as the terms (12.3) and DPA (8.2) describe.
