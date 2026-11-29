import { createClient } from "@/lib/supabase/server";
import { redirectTo } from "@/lib/redirect";

/** POST-only sign-out (a GET link could be triggered cross-site). */
export async function POST() {
  const supabase = await createClient();
  await supabase.auth.signOut();
  return redirectTo("/login", 303);
}
