"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { AuthShell } from "@/components/AuthShell";
import { createClient } from "@/lib/supabase/client";

/**
 * Asks Supabase Auth to email a password reset link. The answer is the same whether or not the
 * address has an account (no account discovery). The link lands on /auth/confirm (token hash,
 * server-side) and then /account/set-password; accounts with two-factor login must enter their
 * code before Supabase accepts the new password.
 */
export default function ForgotPasswordPage() {
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const email = String(new FormData(event.currentTarget).get("email") ?? "").trim();
    const { error: resetError } = await createClient().auth.resetPasswordForEmail(email);
    setBusy(false);
    if (resetError && resetError.status === 429) {
      setError("Too many requests. Please wait a few minutes and try again.");
      return;
    }
    // Any other outcome (including an unknown address) shows the same message.
    setSent(true);
  }

  return (
    <AuthShell
      title="Reset your password"
      intro="Enter the email address you sign in with. We'll email you a link to choose a new password."
      asideTitle="Locked out? It happens."
      asideText="The link works once and expires after an hour. If you use two-factor login, you'll enter your code before setting the new password."
    >
      {sent ? (
        <p role="status">
          If an account exists for that address, a reset link is on its way. Check your inbox (and spam folder).
        </p>
      ) : (
        <form onSubmit={onSubmit} method="post" className="form">
          <label>
            Email
            <input name="email" type="email" autoComplete="email" required maxLength={254} />
          </label>
          {error && <p role="alert" className="error">{error}</p>}
          <button type="submit" disabled={busy}>{busy ? "Sending…" : "Send reset link"}</button>
        </form>
      )}
      <p className="auth-note">
        <Link href="/login">Back to sign in</Link>
      </p>
    </AuthShell>
  );
}
