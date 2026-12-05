/**
 * ZUVOORA Engage embed script. A clinic adds:
 *   <script src="https://API_HOST/widget/v1/loader.js" data-engage-key="PUBLIC_KEY" async></script>
 *
 * It only adds a button and an isolated iframe served by the Engage API. Nothing from the host
 * page is read except its hostname; nothing is written to the host page's storage or cookies.
 * The iframe is refused by the browser unless the page is on one of the clinic's verified
 * domains (frame-ancestors).
 *
 * Buttons or links on the clinic's own page can open the chat (ADR-047):
 *   <button data-engage-open>Ask a question</button>
 *   <a href="#" data-engage-open="booking">Book appointment</a>   (opens the booking steps)
 * The button's colour and text come from the clinic's settings; `data-label` overrides the text.
 */
(() => {
  const script = document.currentScript as HTMLScriptElement | null;
  if (!script || (window as unknown as { __engageLoaded?: boolean }).__engageLoaded) return;
  (window as unknown as { __engageLoaded?: boolean }).__engageLoaded = true;

  const key = script.dataset.engageKey ?? "";
  if (!/^[0-9a-f]{32}$/.test(key)) {
    console.warn("[ZUVOORA Engage] Missing or invalid data-engage-key.");
    return;
  }
  const apiOrigin = new URL(script.src).origin;
  const ownLabel = script.dataset.label ? script.dataset.label.slice(0, 40) : null;

  const button = document.createElement("button");
  button.type = "button";
  button.textContent = ownLabel ?? "Chat with us";
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-expanded", "false");
  button.style.cssText =
    "position:fixed;right:20px;bottom:20px;z-index:2147483000;border:0;border-radius:999px;" +
    "padding:14px 20px;min-height:48px;background:#0b2258;color:#fff;" +
    "font:600 15px system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;" +
    "cursor:pointer;box-shadow:0 8px 24px rgba(11,34,88,.28)";

  let frame: HTMLIFrameElement | null = null;

  function open(mode?: "booking"): void {
    if (frame && mode === "booking" && frame.contentWindow) {
      frame.contentWindow.postMessage({ type: "engage:start-booking" }, apiOrigin);
    }
    if (!frame) {
      frame = document.createElement("iframe");
      const src = new URL("/widget/v1/frame", apiOrigin);
      src.searchParams.set("key", key);
      src.searchParams.set("host", window.location.hostname);
      if (mode === "booking") src.searchParams.set("start", "booking");
      frame.src = src.toString();
      frame.title = "Clinic chat assistant";
      // Scripts and forms inside the frame; new tabs only, for the clinic's privacy notice
      // (ADR-048). No top navigation of the clinic's page, no downloads.
      frame.setAttribute("sandbox",
        "allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox");
      frame.referrerPolicy = "strict-origin";
      frame.style.cssText =
        "position:fixed;right:20px;bottom:84px;z-index:2147483000;width:min(380px,calc(100vw - 40px));" +
        "height:min(580px,calc(100vh - 120px));border:1px solid #dce4f0;border-radius:18px;" +
        "background:#fff;box-shadow:0 18px 48px rgba(11,34,88,.22)";
      document.body.appendChild(frame);
    }
    frame.style.display = "block";
    button.setAttribute("aria-expanded", "true");
    frame.focus();
  }

  function close(): void {
    if (frame) frame.style.display = "none";
    button.setAttribute("aria-expanded", "false");
    button.focus();
  }

  button.addEventListener("click", () => {
    if (frame && frame.style.display !== "none") close();
    else open();
  });

  // Only the Engage frame itself may ask to be closed.
  window.addEventListener("message", (event: MessageEvent) => {
    if (event.origin !== apiOrigin || !frame || event.source !== frame.contentWindow) return;
    if (event.data && (event.data as { type?: string }).type === "engage:close") close();
  });

  // Page buttons: [data-engage-open] opens the chat; [data-engage-open="booking"] the booking steps.
  document.addEventListener("click", (event: MouseEvent) => {
    const target = event.target instanceof Element ? event.target.closest("[data-engage-open]") : null;
    if (!target) return;
    event.preventDefault();
    open(target.getAttribute("data-engage-open") === "booking" ? "booking" : undefined);
  });

  // The clinic's button colour and text (public, cached). Any failure keeps the defaults.
  const hex = /^#[0-9a-f]{6}$/i;
  fetch(new URL(`/widget/v1/launcher?key=${key}`, apiOrigin).toString(), { credentials: "omit" })
    .then((response) => (response.ok ? response.json() : null))
    .then((look: { brand_color?: string; on_brand?: string; label?: string } | null) => {
      if (!look) return;
      if (look.brand_color && hex.test(look.brand_color) && look.on_brand && hex.test(look.on_brand)) {
        button.style.background = look.brand_color;
        button.style.color = look.on_brand;
      }
      if (!ownLabel && typeof look.label === "string" && look.label.trim()) {
        button.textContent = look.label.trim().slice(0, 40);
      }
    })
    .catch(() => undefined);

  document.body.appendChild(button);
})();
