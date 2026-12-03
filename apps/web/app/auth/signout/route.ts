import { createClient } from "@/lib/supabase/server";
import { IDLE_COOKIE } from "@/lib/idle";
import { redirectTo } from "@/lib/redirect";

/**
 * POST-only sign-out (a GET link could be triggered cross-site). `reason=idle` comes from the idle
 * timer (ADR-047): it signs out this browser only and tells the person why on the sign-in page.
 */
export async function POST(request: Request) {
  const form = await request.formData().catch(() => null);
  const idle = form?.get("reason") === "idle";
  const supabase = await createClient();
  await supabase.auth.signOut(idle ? { scope: "local" } : undefined);
  const response = redirectTo(idle ? "/login?reason=idle" : "/login", 303);
  response.cookies.delete(IDLE_COOKIE);
  return response;
}
