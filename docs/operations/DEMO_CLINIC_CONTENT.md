# ZUVOORA Demo Eye Clinic — content for the staging dashboard

The demonstration website at `https://staging-clinic-engage.zuvoora.com` shows exactly this
information, so the chat answers say the same things as the page. **Everything here is fictional**
(the clinic, the address, the phone number, the team); it exists only to demonstrate ZUVOORA
Engage. Enter it once in the **staging** dashboard (`https://staging-engage.zuvoora.com`) for
**ZUVOORA Demo Eye Clinic**, and publish each item. Takes about 20 minutes.

> Tip: copy each value from this page and paste it into the matching field. After saving an item,
> click **Publish** — the chat only uses *published* information.

## 1. Clinic profile (Clinic profile → Edit → Publish)

| Field | Value |
|---|---|
| About | ZUVOORA Demo Eye Clinic is a friendly eye clinic in Wuse 2, Abuja. We offer eye examinations for adults and children, contact lens fittings, glasses and frames, and screening for glaucoma and diabetic eye disease. Our optometrists and our consultant ophthalmologist take time to explain every result in plain language. |
| Public phone | +234 000 000 0000 |
| Public email | *(leave empty)* |
| Website | https://staging-clinic-engage.zuvoora.com |
| Emergency guidance | If you have sudden loss of vision, an injury to the eye, a chemical in the eye or severe eye pain, go to the nearest hospital emergency department immediately. Do not wait for an appointment. |

## 2. Branch and opening hours (Branches & hours → Add → Publish)

| Field | Value |
|---|---|
| Name | Wuse 2 |
| Address | Plot 00, Demo Close, Wuse 2 |
| City | Abuja |
| Phone | +234 000 000 0000 |
| Time zone | Africa/Lagos (Nigeria's time zone) |
| Monday – Friday | 08:00 – 17:00 |
| Saturday | 09:00 – 14:00 |
| Sunday | Closed |
| Notes | Free parking in front of the clinic. The entrance is step-free. |

Make sure **"Publish opening hours for this branch"** is ticked before you save (it is ticked
by default from v0.6.14); then **Publish**.

If an older branch exists for this clinic (for example "Ikoyi" or "Lekki" from earlier tests),
**archive** it so the chat only knows about Wuse 2.

## 3. Services (Services → Add, one by one → Publish each)

| Name | Category | Duration (min) | Price note | Description |
|---|---|---|---|---|
| Comprehensive eye examination | Eye examinations | 30 | ₦15,000 | A full check of your vision and eye health, including a glasses prescription and a look at the back of the eye. Suitable for adults and teenagers. |
| Children's eye test | Eye examinations | 30 | ₦10,000 | A friendly, play-based eye test for children aged 4 and over. A parent or guardian should come with the child. |
| Contact lens fitting | Contact lenses | 45 | ₦20,000, including trial lenses | Measurements, trial lenses and a lesson on putting in, removing and caring for your lenses, with a follow-up check. |
| Glaucoma screening | Screening | 30 | ₦18,000 | Eye pressure measurement, a visual field test and a check of the optic nerve. Recommended every year if you are over 40 or have a family history of glaucoma. |
| Diabetic eye screening | Screening | 30 | ₦18,000 | A check of the retina for changes caused by diabetes. People with diabetes should have one every year. Your pupils may be dilated, so please do not drive afterwards. |
| Glasses and frames | Optical shop | *(leave empty)* | Frames from ₦25,000; lenses priced separately | Frames for adults and children. Bring your prescription, or have an eye examination with us first. Most glasses are ready within 5 working days. |

## 4. FAQs (FAQs → Add, one by one → Publish each)

| Question | Answer |
|---|---|
| Do I need an appointment? | Appointments are recommended so we can see you on time. You can book online from our website or in the chat. Walk-ins are welcome when there is space, but you may need to wait. |
| How long does an eye examination take? | About 30 minutes. Allow up to an hour if your pupils need to be dilated. |
| Do you see children? | Yes. We see children from age 4 for eye tests, with a parent or guardian present. Book a Children's eye test. |
| Do you accept HMO? | Yes, we accept several HMOs. Please bring your HMO card and an ID, and check with your HMO beforehand that eye care is covered by your plan. |
| What should I bring to my appointment? | Your current glasses or contact lenses, any previous prescription, a list of the medicines you take, and your HMO card if you use one. |
| How can I pay? | By cash, POS (debit card) or bank transfer. |
| Is there parking? | Yes, free parking is available in front of the clinic. |
| How do I cancel or change my appointment? | Use the link in your confirmation email, or contact the clinic. Please let us know at least 24 hours before if you cannot come. |

Archive any older test FAQs so the chat only uses these.

## 5. Chat widget look (Chat widget → Look and feel)

| Field | Value |
|---|---|
| Brand colour | `#0e6e70` (deep teal; the website uses the same colour) |
| Chat button text | Chat with us |
| Logo | Upload `docs/brand/demo-eye-clinic-logo.png` (also in `D:\technologies\engage-staging-site`) |
| Greeting | Hello! I'm the ZUVOORA Demo Eye Clinic assistant. I can answer questions about our services, prices and opening hours, and book an appointment for you. How can I help? |

## 6. Booking calendar (Cal.com test account → Event types)

Rename the existing event **"Eye exam"** to **"Comprehensive eye examination"** (30 minutes) and,
optionally, add **"Contact lens fitting"** (45 minutes). Set the availability to match the opening
hours above (Mon–Fri 08:00–17:00, Sat 09:00–14:00, Africa/Lagos). Then in the dashboard →
**Scheduling**, tick both under *Appointment types patients can book* and **Save**.

## 7. Check it (2 minutes)

Open `https://staging-clinic-engage.zuvoora.com` and ask the chat:
"What time do you open on Saturday?" (09:00–14:00) · "How much is an eye test?" (₦15,000) ·
"Do you accept HMO?" · "I want to book an eye test for my daughter" (the booking steps open).
