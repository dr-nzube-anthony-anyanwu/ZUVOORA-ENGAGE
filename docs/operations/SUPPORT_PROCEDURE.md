# Support Procedure (pilot)

> **DRAFT for the founder's completion** (checklist item 50). Prepared 2026-12-03 for the pilot
> with clinics in **Abuja**. The response times are the ones promised in the Clinic Subscription
> Terms (§7.2); keep them in step. This repository is public: real phone numbers and personal
> email addresses go only in the clinics' order forms and the Bitwarden note "Engage incident
> contacts", never here.

## 1. Who we support, and who supports patients

- **ZubeVision supports the clinics**: owners, admins and receptionists who use the dashboard,
  and the chat on the clinic's website.
- **Clinics support their patients.** A patient with a question about an appointment, their data
  or the clinic goes to the clinic. If a patient contacts ZubeVision, we pass the message to the
  clinic the same business day and tell the patient we have done so. We never answer medical
  questions.

## 2. Channels

| Channel | For | Notes |
|---|---|---|
| **Email:** support@engage.zuvoora.com | Everything; the record of every request | Cloudflare Email Routing forwards it to the founder's inbox (set up 2026-12-05); reply from the same address (Gmail "Send mail as"). |
| **Phone / WhatsApp:** [[number in the order form]] | Urgent problems during support hours; outages | Follow up by email so there is a record |
| **Security:** security@engage.zuvoora.com (forwards to the same inbox) | Anyone reporting a vulnerability or a suspected breach | Treated as an incident (INCIDENT_RESPONSE.md) |
| **Privacy:** privacy@engage.zuvoora.com | Data-protection questions and requests | Named in ZubeVision's privacy notice (`/privacy`) and in every clinic's patient notice |

Ask clinics **not to send patient details** (names, phone numbers, message text) by email or
WhatsApp. To point at a conversation or booking, they give its date and time, or a screenshot with
the patient's details covered.

## 3. Hours and response times

Support hours: **Monday to Friday, 09:00–17:00 West Africa Time (WAT)**, excluding Nigerian public
holidays. [[Founder to confirm.]]

| Priority | Examples | First response | Target to fix or work around |
|---|---|---|---|
| **P1 Urgent** | Chat or dashboard down for the clinic; bookings failing; suspected data exposure | **1 hour, any day** (data exposure: start the incident runbook at once) | Same day |
| **P2 High** | One important feature not working (no confirmation emails, calendar disconnected, documents cannot be uploaded) | **4 working hours** | 2 business days |
| **P3 Normal** | How-to questions, content help, small bugs with a workaround | **1 business day** | As agreed |
| **P4 Low** | Suggestions, feature requests | **3 business days** | Considered for the roadmap |

P1 and P2 problems that affect more than one clinic, or any personal data, become incidents
(INCIDENT_RESPONSE.md §3).

## 4. Handling a request

1. **Acknowledge** within the response time, with the priority and what happens next.
2. **Check it is really the clinic** before changing anything or sharing data: the request comes
   from an owner or admin email listed for that clinic, or is confirmed on a call to the owner.
3. **Diagnose** with the tools that do not expose patient data first: the clinic's dashboard view
   (as their team sees it), the platform console, uptime monitors, logs (which hold no message
   text). Look at conversations only if needed to solve the problem, and note that you did.
4. **Fix or work around**, then confirm with the clinic that it is solved.
5. **Record it** in the support log (§7).

## 5. Common requests

| Request | How |
|---|---|
| Invite or remove a team member, change a role | The clinic owner or admin does it in **Team**; we guide them |
| Forgotten password | "Forgot your password?" on the sign-in page; if two-factor login was lost, we reset it after verifying the person with the owner (Supabase dashboard) |
| Wrong or out-of-date answer from the assistant | The clinic updates its profile, services, FAQs or documents and publishes; we help find the source (the inbox shows why each answer was given) |
| Calendar disconnected or bookings failing | Check **Scheduling** (status, key), reconnect with a new Cal.com key; P2 |
| Chat not showing on the website | Check the website domain is verified, the chat is on and the snippet is on the page |
| Change of plan or limits | Platform console (subscription); confirm in writing |
| A patient wants a copy, correction or deletion of their data | The clinic is the controller: it decides. We help within 10 business days (DPA §6): find the conversation, call-back or appointment; correct or delete it on the clinic's written instruction; record what was done |
| The clinic wants all its data | Platform console → the clinic → **Download data export (ZIP)**; send it through a secure link with a separate password, never as a plain email attachment; delete our copy afterwards |
| The clinic leaves | Export on request, then **Close clinic for good**; deleted automatically after 30 days or sooner on request (ADR-046, `PRODUCTION_DEPLOYMENT.md` §4) |

## 6. Pilot rhythm

- **Onboarding** (one clinic at a time): the steps in the pilot schedule of the terms, with a
  test booking before the chat is switched on.
- **Check-ins:** after week 1, then every 2 weeks: what worked, what patients asked that the
  assistant could not answer (the analytics "unanswered topics"), problems, ideas.
- **Planned maintenance:** announced by email at least 2 business days ahead; deployments are
  normally done outside clinic hours.
- **Outage notice:** affected clinics are told when an outage passes 30 minutes, and again when it
  is over.

## 7. Support log

One line per request in a private spreadsheet (not this repository; no patient details):

```text
Date/time (WAT) | Clinic | From (role) | Channel | Priority | Summary | Actions | Resolved (date/time) | Incident? (ID)
```

Review it at each check-in and monthly: recurring questions become FAQ or documentation
improvements, recurring problems become fixes.
