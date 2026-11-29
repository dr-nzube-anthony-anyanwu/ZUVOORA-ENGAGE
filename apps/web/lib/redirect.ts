import { NextResponse } from "next/server";

/**
 * Redirect to a path on THIS site with a relative `Location` header.
 *
 * Behind the reverse proxy, the standalone server's `request.url` carries its own bind address
 * (e.g. `https://0.0.0.0:3073`), so `new URL(path, request.url)` sent visitors to an unreachable
 * address. A relative Location (RFC 9110 §10.2.2) is resolved by the browser against the address
 * it is actually on. `path` must be a same-site path (use `safeNextPath` for user input).
 */
export function redirectTo(path: string, status: 303 | 307 = 307): NextResponse {
  if (!path.startsWith("/") || path.startsWith("//") || path.includes("\\")) {
    throw new Error("redirectTo only accepts same-site paths");
  }
  return new NextResponse(null, { status, headers: { Location: path } });
}
