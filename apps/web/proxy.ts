import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

const PROTECTED_PREFIXES = ["/dashboard", "/clinics", "/mfa", "/account"];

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
  if (!signedIn && PROTECTED_PREFIXES.some((p) => path === p || path.startsWith(`${p}/`))) {
    return NextResponse.redirect(publicUrl(request, "/login"));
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
