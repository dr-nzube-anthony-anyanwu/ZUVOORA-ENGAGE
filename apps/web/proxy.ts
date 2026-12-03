import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { IDLE_COOKIE, idleTimeoutSeconds } from "@/lib/idle";

const PROTECTED_PREFIXES = ["/dashboard", "/clinics", "/platform", "/mfa", "/account"];
const HEARTBEAT_PATH = "/auth/heartbeat";

/**
 * Refreshes the Supabase session cookie and redirects anonymous users away from protected pages.
 * This is a usability layer only: every data request is authorised again by the API and RLS.
 */
export async function proxy(request: NextRequest) {
  let response = NextResponse.next({ request });

  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
    {
      cookies: {
        getAll() {
          return request.cookies.getAll();
        },
        setAll(cookiesToSet) {
          for (const { name, value } of cookiesToSet) request.cookies.set(name, value);
          response = NextResponse.next({ request });
          for (const { name, value, options } of cookiesToSet) {
            response.cookies.set(name, value, options);
          }
        },
      },
    },
  );

  // getClaims() verifies the JWT signature (via the project's JWKS); do not trust getSession() here.
  const { data } = await supabase.auth.getClaims();
  const signedIn = Boolean(data?.claims?.sub);

  const path = request.nextUrl.pathname;
  const isProtected = PROTECTED_PREFIXES.some((p) => path === p || path.startsWith(`${p}/`));
  if (!signedIn && isProtected) {
    return NextResponse.redirect(publicUrl(request, "/login"));
  }

  // Idle sign-out (ADR-047). Only real activity keeps a session alive: a page the person opens, a
  // form they submit, or the browser's heartbeat while they are active. Background fetches (link
  // prefetching, refreshes) are ignored, so an unattended screen still times out.
  if (signedIn && (isProtected || path === HEARTBEAT_PATH)) {
    const now = Date.now();
    const last = Number(request.cookies.get(IDLE_COOKIE)?.value);
    if (Number.isFinite(last) && last > 0 && now - last > idleTimeoutSeconds() * 1000) {
      await supabase.auth.signOut({ scope: "local" });  // this browser only, not other devices
      const out = NextResponse.redirect(publicUrl(request, "/login?reason=idle"));
      for (const cookie of response.cookies.getAll()) out.cookies.set(cookie);
      out.cookies.delete(IDLE_COOKIE);
      return out;
    }
    const activity = request.headers.get("sec-fetch-mode") === "navigate"
      || request.headers.has("next-action")
      || path === HEARTBEAT_PATH
      || !Number.isFinite(last) || last <= 0;
    if (activity) {
      response.cookies.set(IDLE_COOKIE, String(now), {
        httpOnly: true,
        sameSite: "lax",
        secure: request.headers.get("x-forwarded-proto") === "https" || request.nextUrl.protocol === "https:",
        path: "/",
        maxAge: 12 * 60 * 60,
      });
    }
  }
  return response;
}

/**
 * An absolute URL on the address the visitor actually used. Behind Caddy, `request.nextUrl` carries
 * the server's own bind address (e.g. 0.0.0.0:3073), which a browser cannot reach. Caddy passes
 * the original Host (only our configured site names reach the web container) and sets
 * X-Forwarded-Proto; both are format-checked, with nextUrl as the fallback (local development).
 */
function publicUrl(request: NextRequest, path: string): URL {
  const host = request.headers.get("host");
  const forwarded = request.headers.get("x-forwarded-proto");
  const proto = forwarded === "https" || forwarded === "http" ? forwarded : request.nextUrl.protocol.slice(0, -1);
  if (host && /^[a-z0-9.-]+(:[0-9]{1,5})?$/i.test(host)) return new URL(path, `${proto}://${host}`);
  const url = request.nextUrl.clone();
  url.pathname = path;
  url.search = "";
  return url;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|healthz|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)"],
};
