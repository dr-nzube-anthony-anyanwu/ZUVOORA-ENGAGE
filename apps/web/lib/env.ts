/**
 * Browser-safe configuration. ONLY public values belong here: the Supabase project URL and the
 * publishable key are designed to be public; authorisation is enforced by the API and RLS.
 * Never add the Supabase secret/service-role key, database URLs or provider API keys.
 */
function required(name: string, value: string | undefined): string {
  if (!value) {
    throw new Error(`Missing required environment variable ${name}`);
  }
  return value;
}

export const publicEnv = {
  supabaseUrl: required("NEXT_PUBLIC_SUPABASE_URL", process.env.NEXT_PUBLIC_SUPABASE_URL),
  supabasePublishableKey: required(
    "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
  ),
};

/** Only paths on this site may be used as post-auth redirect targets (no open redirects). */
export function safeNextPath(next: string | null | undefined, fallback = "/dashboard"): string {
  // Control characters are refused too: browsers drop tabs/newlines, so "/\t/evil.example" would
  // become the protocol-relative "//evil.example".
  if (
    !next ||
    !next.startsWith("/") ||
    next.startsWith("//") ||
    next.includes("\\") ||
    /[\u0000-\u001f\u007f]/.test(next)
  ) {
    return fallback;
  }
  return next;
}
