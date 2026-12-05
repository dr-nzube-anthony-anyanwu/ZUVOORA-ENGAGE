# ruff: noqa: E501 - the notice is an HTML template; long lines keep its markup readable.
"""The patient privacy notice Engage shows for each clinic (ADR-048).

Text from `docs/legal/pilot/PATIENT_PRIVACY_NOTICE.md` (the version clinics accept in the Pilot
Agreement, clause 5.6). Only the clinic's published name and contact details are filled in, all
HTML-escaped. The page is static: no scripts, no images, no requests to anything else.

The `email_off` markers (and `no-transform` on the response) stop Cloudflare's email obfuscation:
it would replace every address with "[email protected]" plus a decoding script, which the page's
CSP rightly blocks, so patients would see no contact address.
"""

from __future__ import annotations

from html import escape

_STYLE = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body { margin: 0; background: #f5f8fc; color: #1a2a4a; font: 16px/1.6 system-ui, -apple-system,
  "Segoe UI", Roboto, Arial, sans-serif; }
main { max-width: 760px; margin: 0 auto; padding: 32px 20px 64px; }
h1 { color: #0b2258; font-size: 28px; line-height: 1.25; margin: 0 0 12px; }
h2 { color: #0b2258; font-size: 20px; margin: 28px 0 8px; }
p, li { margin: 0 0 10px; }
table { width: 100%; border-collapse: collapse; margin: 8px 0 12px; background: #fff; }
th, td { text-align: left; vertical-align: top; padding: 10px 12px; border: 1px solid #dce4f0; }
th { background: #0b2258; color: #fff; }
.note { background: #fff4dc; color: #6b4500; border-radius: 10px; padding: 12px 14px; }
.contact { background: #fff; border: 1px solid #dce4f0; border-radius: 10px; padding: 12px 14px; }
footer { margin-top: 32px; color: #4a5b78; font-size: 14px; }
a { color: #0058c8; }
"""


def _contact(phone: str | None, email: str | None, website: str | None) -> str:
    ways = []
    if phone:
        ways.append(f"phone {escape(phone)}")
    if email:
        ways.append(f'email <a href="mailto:{escape(email)}">{escape(email)}</a>')
    if website and website.startswith(("https://", "http://")):
        ways.append(f'website <a href="{escape(website)}" rel="noopener">{escape(website)}</a>')
    if not ways:
        return "contact the clinic using the details on its website."
    return "contact the clinic: " + ", ".join(ways) + "."


def render(clinic: str, phone: str | None, email: str | None, website: str | None) -> str:
    name = escape(clinic)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Privacy notice: {name} website chat</title>
<style>{_STYLE}</style></head>
<body><!--email_off--><main>
<h1>How {name} uses your information in the website chat</h1>
<p>This notice explains what happens to your information when you use the chat assistant on
{name}'s website. {name} decides how your information is used; ZubeVision Technologies Ltd provides
the chat (ZUVOORA Engage) and handles the information only on the clinic's instructions.</p>
<p class="contact"><strong>Questions about your information:</strong> {_contact(phone, email, website)}</p>

<h2>The chat assistant</h2>
<ul>
<li>It is an <strong>automated assistant</strong> for clinic information: opening hours, services,
prices, preparing for a visit, booking. <strong>It does not give medical advice.</strong></li>
<li><strong>In an emergency</strong> (sudden loss of vision, an eye injury, a chemical in the eye,
severe pain), go to the nearest hospital emergency department straight away.</li>
<li>You can ask for a member of the clinic's team at any time.</li>
</ul>

<h2>What is collected, and why</h2>
<table>
<thead><tr><th scope="col">When you…</th><th scope="col">We collect</th><th scope="col">Why</th></tr></thead>
<tbody>
<tr><td>Chat</td><td>Your messages and the time</td><td>To answer your questions</td></tr>
<tr><td>Ask to be contacted</td><td>Your name, phone and/or email, and your note</td>
<td>To call or email you back (you agree with the tick box)</td></tr>
<tr><td>Book an appointment</td><td>Your name, email, optional phone, time zone, the appointment</td>
<td>To book, confirm and remind you, and manage changes (you agree with the tick box)</td></tr>
<tr><td>Use the chat</td><td>Technical data such as your IP address, briefly</td>
<td>To keep the service working and secure</td></tr>
</tbody></table>
<p class="note"><strong>Please do not type medical details into the chat.</strong> The chat does not
use cookies or store anything in your browser. Your information is never sold or used for
advertising.</p>

<h2>Automated answers</h2>
<p>To answer some questions, your question and the last few messages are sent, with the clinic's
published information, to an artificial-intelligence service that keeps no copy and does not use
it for training. Your contact details from the call-back or booking forms are never sent to it.
Safety rules check for emergencies and medical questions before any AI is used.</p>

<h2>Who else handles your information</h2>
<p>ZubeVision Technologies Ltd and its service providers for hosting, storage, email, network
security and AI processing; and the clinic's appointment calendar provider when you book. Some of
these providers are <strong>outside Nigeria</strong>, mainly in the European Union and some in the
United States, and are bound to protect your information.</p>

<h2>How long it is kept</h2>
<table>
<thead><tr><th scope="col">Information</th><th scope="col">Kept for</th></tr></thead>
<tbody>
<tr><td>Chat messages and call-back requests</td><td>12 months after the last message, then deleted automatically</td></tr>
<tr><td>Appointment details</td><td>12 months after the appointment, then deleted automatically</td></tr>
<tr><td>Encrypted backup copies</td><td>up to 31 days longer</td></tr>
</tbody></table>

<h2>Your rights</h2>
<p>Under the Nigeria Data Protection Act 2023 you can ask to see, correct or delete your
information, object to how it is used, or withdraw your consent at any time, by contacting the
clinic as shown above. You can also complain to the Nigeria Data Protection Commission.</p>

<footer>The chat on this clinic's website is provided by ZUVOORA Engage, a product of ZubeVision
Technologies Ltd (privacy@engage.zuvoora.com).</footer>
</main><!--/email_off--></body></html>
"""
