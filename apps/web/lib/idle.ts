/**
 * Idle sign-out (ADR-047): after IDLE_TIMEOUT_MINUTES without activity (default 15) a signed-in
 * person is signed out, so an unattended screen does not stay open. Read at runtime on the server,
 * so tests can use a short value.
 */
export const IDLE_COOKIE = "engage_last_active";
const DEFAULT_MINUTES = 15;

export function idleTimeoutSeconds(): number {
  const minutes = Number.parseFloat(process.env.IDLE_TIMEOUT_MINUTES ?? "");
  if (!Number.isFinite(minutes)) return DEFAULT_MINUTES * 60;
  return Math.round(Math.min(Math.max(minutes, 0.25), 240) * 60);  // 15 seconds to 4 hours
}
