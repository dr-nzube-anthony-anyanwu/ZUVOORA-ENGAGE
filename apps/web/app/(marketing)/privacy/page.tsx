import Link from "next/link";

export const metadata = { title: "Privacy notice" };

const PRIVACY_EMAIL = "privacy@engage.zuvoora.com";

/** ZubeVision's own privacy notice (ADR-048): visitors, demo requests and clinic staff accounts.
 *  Patients using a clinic's chat are covered by that clinic's notice, served by the widget at
 *  /widget/v1/privacy. Every statement here matches what the system does today. */
export default function PrivacyPage() {
  return (
    <div className="mk-page">
      <div className="mk-container mk-page-narrow">
        <p className="mk-eyebrow">Privacy</p>
        <h1>Privacy notice</h1>
        <p className="mk-lead">
          How ZubeVision Technologies Ltd handles personal information for ZUVOORA Engage: this
          website, demo requests and the accounts of clinic staff.
        </p>

        <h2>Who we are</h2>
        <p>
          ZUVOORA Engage is a product of ZubeVision Technologies Ltd, a company registered in Nigeria
          and based in Abuja. Questions and requests about your information:{" "}
          <a href={`mailto:${PRIVACY_EMAIL}`}>{PRIVACY_EMAIL}</a>.
        </p>

        <h2>Patients using a clinic&apos;s chat</h2>
        <p>
          The chat on a clinic&apos;s website is provided by us <strong>on behalf of that clinic</strong>.
          The clinic decides how your information is used, and its privacy notice is linked from the
          chat itself (&quot;Privacy&quot;). Please contact the clinic first; we help the clinic answer
          your request. The chat gives administrative information only, never medical advice, and
          asks you not to type medical details.
        </p>

        <h2>What we collect</h2>
        <ul>
          <li>
            <strong>Website visitors:</strong> technical data needed to deliver and protect the site,
            such as your IP address, the time and the page requested. No advertising or analytics
            cookies, and no tracking across other websites.
          </li>
          <li>
            <strong>Demo requests:</strong> your name, role, clinic, city, country, email, optional
            phone number, your interest and message, and your consent.
          </li>
          <li>
            <strong>Clinic staff accounts:</strong> email address, password (stored only as a secure
            hash by our sign-in provider), two-factor settings, your role and clinic, and a record of
            important actions (for example publishing content or changing a setting).
          </li>
        </ul>

        <h2>Why we use it</h2>
        <ul>
          <li>To run and secure the website and service, and prevent abuse.</li>
          <li>To answer your demo request and follow it up (you agree with the tick box).</li>
          <li>To provide dashboard accounts, sign-in and two-factor authentication to clinics.</li>
          <li>To keep an audit trail of important actions, for security and accountability.</li>
          <li>To send service emails such as invitations, password resets and alerts.</li>
        </ul>
        <p>We never sell personal information, use it for advertising, or use it to train AI models.</p>

        <h2>Who else handles it</h2>
        <p>
          Our service providers, each bound to protect it and to use it only on our instructions:
          Supabase (database, sign-in and file storage, European Union), Contabo (servers, European
          Union), Cloudflare (network security and email forwarding, global), Resend (sending email,
          European Union region of a US company), Backblaze (encrypted backups, United States) and,
          for the chat&apos;s automated answers only, OpenRouter (United States), which uses AI
          providers that keep no copy. Some of these are <strong>outside Nigeria</strong>.
        </p>

        <h2>How long we keep it</h2>
        <ul>
          <li>Demo requests: 12 months, then deleted automatically.</li>
          <li>Audit records: 24 months, then deleted automatically.</li>
          <li>
            Clinic data: while the clinic uses the service; when a clinic closes its account,
            everything is deleted 30 days later. Staff sign-in accounts are deleted on request.
          </li>
          <li>Encrypted backups: up to 31 days.</li>
        </ul>

        <h2>How we protect it</h2>
        <p>
          Encryption in transit and at rest, strict separation between clinics enforced in the
          database, two-factor authentication for administrators, virus scanning of uploaded files,
          and nightly encrypted backups that we test by restoring them. If a breach affects you, we
          will tell you and the regulator as the law requires.
        </p>

        <h2>Your rights</h2>
        <p>
          Under the Nigeria Data Protection Act 2023 you can ask to see, correct or delete your
          information, object to how it is used, or withdraw your consent at any time, by writing to{" "}
          <a href={`mailto:${PRIVACY_EMAIL}`}>{PRIVACY_EMAIL}</a>. You can also complain to the
          Nigeria Data Protection Commission.
        </p>

        <h2>Changes</h2>
        <p>
          We publish any change on this page with a new date. See also our{" "}
          <Link href="/accessibility">accessibility statement</Link>.
        </p>

        <p className="mk-fineprint">Last updated: 5 December 2026.</p>
      </div>
    </div>
  );
}
