/**
 * Phase 3b acceptance: the widget works only on the clinic's verified website; the browser itself
 * refuses to show it elsewhere (frame-ancestors). Messages are shown as text; handover works.
 */
import { expect, test } from "@playwright/test";
import type { E2EFixtures } from "./fixtures";

const fx = (): E2EFixtures => JSON.parse(process.env.E2E_FIXTURES ?? "null");

test("widget chat and handover work on the verified clinic website", async ({ page }) => {
  const { widgetKey, clinicSite, runId } = fx();
  await page.goto(`http://${clinicSite}:4180/?key=${widgetKey}`);
  await page.getByRole("button", { name: "Chat with us" }).click();
  const chat = page.frameLocator('iframe[title="Clinic chat assistant"]');
  await expect(chat.getByText(`Hello from E2E Clinic A ${runId}`)).toBeVisible();

  // The clinic's patient privacy notice (ADR-048) opens in a new tab, named for this clinic.
  const privacy = chat.getByRole("link", { name: "Privacy", exact: true });
  await expect(privacy).toHaveAttribute("target", "_blank");
  const [notice] = await Promise.all([page.context().waitForEvent("page"), privacy.click()]);
  await notice.waitForLoadState();
  await expect(notice.getByRole("heading", { level: 1 })).toContainText(`E2E Clinic A ${runId}`);
  await expect(notice.getByText("It does not give medical advice.", { exact: false })).toBeVisible();
  await notice.close();

  await chat.getByLabel("Your message").fill('<img src=x onerror="parent.__xss=1"> Are you open on Saturday?');
  await chat.getByRole("button", { name: "Send", exact: true }).click();
  await expect(chat.getByText(/<img src=x onerror=/)).toBeVisible();  // shown as text
  // Answered only from published data: the Lekki branch's Saturday hours published by
  // clinic-admin.spec (runs first), or — when this file runs alone — an honest "not published".
  await expect(
    chat.getByText(/Lekki: open 09:00.13:00 on Saturday|hasn't published its opening hours/),
  ).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined();

  // A person is always reachable, even after a good answer.
  // (When this file runs alone the hours are unpublished, so the form is already open.)
  const contact = chat.getByRole("button", { name: "Contact the clinic team" });
  if (await contact.isVisible()) await contact.click();
  await chat.getByLabel("Phone").fill("+234 801 000 0000");

  // The form folds away so the conversation can be read, keeps what was typed, and can be closed.
  const hide = chat.getByRole("button", { name: "Hide" });
  await expect(hide).toHaveAttribute("aria-expanded", "true");
  await hide.click();
  await expect(chat.getByLabel("Phone")).toBeHidden();
  await expect(chat.getByText("Ask the clinic team to contact you", { exact: true })).toBeVisible();
  const show = chat.getByRole("button", { name: "Show" });
  await expect(show).toHaveAttribute("aria-expanded", "false");
  await show.click();
  await expect(chat.getByLabel("Phone")).toHaveValue("+234 801 000 0000");
  await chat.getByRole("button", { name: "Close the contact form" }).click();
  await expect(chat.getByLabel("Phone")).toBeHidden();
  await chat.getByRole("button", { name: "Contact the clinic team" }).click();
  await expect(chat.getByLabel("Phone")).toHaveValue("+234 801 000 0000");

  await chat.getByRole("checkbox").check();
  await chat.getByRole("button", { name: "Send my details" }).click();
  await expect(chat.getByText(/clinic team has your details/)).toBeVisible();
});

test("the receptionist works the call-back request from the inbox", async ({ page }) => {
  const { tenantA, receptionistA } = fx();
  await page.goto("/login");
  await page.getByLabel("Email").fill(receptionistA.email);
  await page.getByLabel("Password").fill(receptionistA.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("**/dashboard");

  await page.goto(`/clinics/${tenantA}`);
  await page.getByRole("link", { name: /^Inbox/ }).click();
  await expect(page.getByRole("link", { name: /^Inbox/ })).toContainText("1");
  await expect(page.getByRole("cell", { name: "+234 801 000 0000" })).toBeVisible();
  await page.getByRole("link", { name: "Visitor (no name given)" }).click();

  // The visitor's text is shown as text, never as HTML.
  const transcript = page.getByRole("list").filter({ hasText: "Are you open on Saturday?" });
  await expect(transcript).toContainText('<img src=x onerror="parent.__xss=1">');
  const request = page.getByRole("heading", { name: /Call-back request/ });
  await expect(request).toContainText("New");

  await page.getByRole("button", { name: "I'm handling this" }).click();
  await expect(request).toContainText("In progress");
  await page.getByRole("button", { name: "Mark as resolved" }).click();
  await expect(request).toContainText("Resolved");
  await expect(page.getByText("(by you)")).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Close conversation" }).click();
  await expect(page.getByText("Closed", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Close conversation" })).toHaveCount(0);

  await page.goto(`/clinics/${tenantA}/inbox`);
  await expect(page.getByText("No one is waiting for a call back.")).toBeVisible();
});

test("the browser refuses to show the widget on an unverified website", async ({ page }) => {
  const { widgetKey, otherSite, runId } = fx();
  const blocked: string[] = [];
  page.on("console", (message) => {
    if (/frame-ancestors|Refused to frame/i.test(message.text())) blocked.push(message.text());
  });
  await page.goto(`http://${otherSite}:4180/?key=${widgetKey}`);
  await page.getByRole("button", { name: "Chat with us" }).click();
  await expect.poll(() => blocked.length).toBeGreaterThan(0);
  const chat = page.frameLocator('iframe[title="Clinic chat assistant"]');
  await expect(chat.getByText(`Hello from E2E Clinic A ${runId}`)).toHaveCount(0);
});

test("owner sees the embed snippet; receptionist cannot change the widget", async ({ page }) => {
  const { tenantA, ownerA, receptionistA, widgetKey } = fx();
  for (const [user, editable] of [[ownerA, true], [receptionistA, false]] as const) {
    await page.goto("/login");
    await page.getByLabel("Email").fill(user.email);
    await page.getByLabel("Password").fill(user.password);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL("**/dashboard");
    await page.goto(`/clinics/${tenantA}/widget`);
    await expect(page.getByLabel("Embed snippet")).toContainText(`data-engage-key="${widgetKey}"`);
    await expect(page.getByRole("button", { name: "Turn chat off" })).toHaveCount(editable ? 1 : 0);
    await page.context().clearCookies();
  }
});

test("buttons on the clinic's own page open the chat and the booking steps", async ({ page }) => {
  const { widgetKey, clinicSite, runId } = fx();
  await page.goto(`http://${clinicSite}:4180/?key=${widgetKey}`);
  await page.getByRole("button", { name: "Ask a question" }).click();
  const chat = page.frameLocator('iframe[title="Clinic chat assistant"]');
  await expect(chat.getByText(`Hello from E2E Clinic A ${runId}`)).toBeVisible();
  // With the chat already open, "Book appointment" asks it for the booking steps. Clinic A's
  // calendar is connected by widget-booking.spec; when this file runs alone it has none, and the
  // patient is offered a call-back instead.
  await page.getByRole("link", { name: "Book appointment" }).click();
  await expect(chat.getByText(/What would you like to book\?|Online booking isn't available/)).toBeVisible();
});

test("only the page that embeds the chat can ask it for the booking steps", async ({ page }) => {
  const { widgetKey, clinicSite } = fx();
  await page.goto(`http://${clinicSite}:4180/?key=${widgetKey}`);
  await page.getByRole("button", { name: "Ask a question" }).click();
  const chat = page.frameLocator('iframe[title="Clinic chat assistant"]');
  await expect(chat.getByRole("log")).toBeVisible();
  // Another window (here a helper frame on the same page) sends the same message: ignored.
  await page.evaluate(() => {
    const target = document.querySelector<HTMLIFrameElement>('iframe[title="Clinic chat assistant"]')!;
    const helper = document.createElement("iframe");
    helper.style.display = "none";
    document.body.append(helper);
    const origin = new URL(target.src).origin;
    (helper.contentWindow as unknown as { eval: (code: string) => void }).eval(
      `parent.document.querySelector('iframe[title="Clinic chat assistant"]').contentWindow`
      + `.postMessage({ type: "engage:start-booking" }, ${JSON.stringify(origin)})`,
    );
  });
  await page.waitForTimeout(1500);
  await expect(chat.getByText(/What would you like to book\?|Online booking isn't available/)).toHaveCount(0);
});
