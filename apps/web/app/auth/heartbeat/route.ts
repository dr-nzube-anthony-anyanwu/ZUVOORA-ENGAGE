/**
 * Idle sign-out heartbeat (ADR-047). The browser calls it at most once a minute while the person is
 * active; the proxy records the activity (or signs out a session that was already idle). The
 * response itself carries nothing.
 */
export const dynamic = "force-dynamic";

export function GET(): Response {
  return new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
}
