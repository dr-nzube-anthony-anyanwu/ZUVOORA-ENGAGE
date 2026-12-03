"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Idle sign-out (ADR-047). Activity in any of the person's tabs keeps them signed in; after
 * `timeoutSeconds` without any, they are signed out. A warning appears one minute before. While
 * they are active, a heartbeat at most once a minute tells the server, which enforces the same
 * limit on its side (proxy.ts), so a long form being typed never counts as idle.
 */
const STORAGE_KEY = "engage:last-activity";
const HEARTBEAT_MS = 60_000;
const ACTIVITY_EVENTS = ["pointerdown", "keydown", "wheel", "touchstart", "scroll"] as const;

function readShared(): number | null {
  try {
    const value = Number(window.localStorage.getItem(STORAGE_KEY));
    return Number.isFinite(value) && value > 0 ? value : null;
  } catch {
    return null;
  }
}

function writeShared(value: number): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, String(value));
  } catch {
    // Private browsing or blocked storage: this tab still times out on its own.
  }
}

export function IdleSignOut({ timeoutSeconds }: { timeoutSeconds: number }) {
  const timeoutMs = timeoutSeconds * 1000;
  const warnMs = Math.max(timeoutMs - 60_000, Math.round(timeoutMs / 2));
  const lastActivity = useRef(0);  // set when mounted (no clock reads during render)
  const lastHeartbeat = useRef(0);
  const signingOut = useRef(false);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const stayButton = useRef<HTMLButtonElement>(null);

  const signOut = useCallback(() => {
    if (signingOut.current) return;
    signingOut.current = true;
    const form = document.createElement("form");
    form.method = "post";
    form.action = "/auth/signout";
    const reason = document.createElement("input");
    reason.type = "hidden";
    reason.name = "reason";
    reason.value = "idle";
    form.append(reason);
    document.body.append(form);
    form.submit();
  }, []);

  const heartbeat = useCallback(() => {
    lastHeartbeat.current = Date.now();
    fetch("/auth/heartbeat", { cache: "no-store", credentials: "same-origin" })
      .then((response) => {
        // The server had already timed the session out: it answered with the sign-in page.
        if (response.redirected && new URL(response.url).pathname === "/login") signOut();
      })
      .catch(() => undefined);
  }, [signOut]);

  const markActive = useCallback(() => {
    if (signingOut.current) return;
    const now = Date.now();
    lastActivity.current = now;
    writeShared(now);
    setSecondsLeft(null);
    if (now - lastHeartbeat.current >= HEARTBEAT_MS) heartbeat();
  }, [heartbeat]);

  useEffect(() => {
    const mounted = Date.now();
    lastActivity.current = mounted;
    lastHeartbeat.current = mounted;
    writeShared(mounted);
    let lastMove = 0;
    const onMove = () => {  // mouse movement counts too, checked at most every 5 seconds
      const now = Date.now();
      if (now - lastMove > 5_000) {
        lastMove = now;
        markActive();
      }
    };
    const onStorage = (event: StorageEvent) => {
      if (event.key !== STORAGE_KEY || !event.newValue) return;
      const value = Number(event.newValue);
      if (Number.isFinite(value) && value > lastActivity.current) {
        lastActivity.current = value;
        setSecondsLeft(null);
      }
    };
    for (const name of ACTIVITY_EVENTS) window.addEventListener(name, markActive, { passive: true });
    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("storage", onStorage);
    const timer = window.setInterval(() => {
      const shared = readShared();
      if (shared && shared > lastActivity.current) lastActivity.current = shared;
      const idle = Date.now() - lastActivity.current;
      if (idle >= timeoutMs) signOut();
      else if (idle >= warnMs) setSecondsLeft(Math.ceil((timeoutMs - idle) / 1000));
      else setSecondsLeft(null);
    }, 1_000);
    return () => {
      for (const name of ACTIVITY_EVENTS) window.removeEventListener(name, markActive);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("storage", onStorage);
      window.clearInterval(timer);
    };
  }, [markActive, signOut, timeoutMs, warnMs]);

  const warning = secondsLeft !== null;
  useEffect(() => {
    if (warning) stayButton.current?.focus();
  }, [warning]);

  if (!warning) return null;
  return (
    <div className="idle-backdrop">
      <div role="alertdialog" aria-modal="true" aria-labelledby="idle-title" aria-describedby="idle-text"
           className="idle-dialog">
        <h2 id="idle-title">Are you still there?</h2>
        <p id="idle-text">
          For your patients&apos; privacy, you will be signed out in{" "}
          <strong>{secondsLeft} seconds</strong> because there has been no activity.
        </p>
        <button ref={stayButton} type="button" onClick={() => { markActive(); heartbeat(); }}>
          Stay signed in
        </button>
      </div>
    </div>
  );
}
