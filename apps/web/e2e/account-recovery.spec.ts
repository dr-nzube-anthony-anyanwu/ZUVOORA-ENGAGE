/**
 * Phase 6F: "Forgot your password?" — the reset email (local Mailpit) carries a token-hash link
 * to /auth/confirm; the new password works and the old one stops working. An account with
 * two-factor login must enter its code before the new password is accepted. An unknown address
 * gets the same answer as a known one.
 */
import { randomBytes } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";
import { createUser, enrolTotp, localStack, totp, type E2EUser } from "./fixtures";

const MAILPIT = process.env.E2E_MAILPIT_URL ?? "http://127.0.0.1:54324";
const stack = localStack();
const runId = randomBytes(4).toString("hex");
const created: E2EUser[] = [];

test.afterAll(async () => {
  for (const user of created) {
    await fetch(`${stack.API_URL}/auth/v1/admin/users/${user.id}`, {
      method: "DELETE",
      headers: { apikey: stack.SECRET_KEY, Authorization: `Bearer ${stack.SECRET_KEY}` },
    });
  }
});

/** The reset link from the newest email to `email` in the local Mailpit inbox. */
async function resetLink(email: string): Promise<string> {
  const deadline = Date.now() + 20_000;
  while (Date.now() < deadline) {
    const search = await fetch(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:"${email}"`)}`);
    const { messages } = (await search.json()) as { messages: { ID: string }[] };
    if (messages.length) {
      const message = (await (await fetch(`${MAILPIT}/api/v1/message/${messages[0].ID}`)).json()) as {
        Subject: string;
        HTML: string;
      };
      expect(message.Subject).toBe("Reset your ZUVOORA Engage password");
      const href = /href="([^"]+)"/.exec(message.HTML)?.[1];
      if (!href) throw new Error("no link in the reset email");
      return href.replaceAll("&amp;", "&");
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error(`no reset email for ${email}`);
}

async function requestReset(page: Page, email: string) {
  await page.goto("/login");
  await page.getByRole("link", { name: "Forgot your password?" }).click();
  await page.waitForURL("**/forgot-password");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByRole("status")).toContainText("If an account exists for that address");
}

async function setPassword(page: Page, password: string) {
  await page.getByLabel("New password").fill(password);
  await page.getByLabel("Confirm password").fill(password);
  await page.getByRole("button", { name: "Save password" }).click();
  await page.waitForURL("**/dashboard");
}

async function signIn(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("a forgotten password is reset by email link; the old password stops working", async ({ page }) => {
  const user = await createUser(stack, "reset", runId);
  created.push(user);
  await requestReset(page, user.email);

  const link = await resetLink(user.email);
  const url = new URL(link);
  expect(url.pathname).toBe("/auth/confirm");
  expect(url.searchParams.get("type")).toBe("recovery");
  expect(url.searchParams.get("next")).toBe("/account/set-password");

  await page.goto(link);
  await page.waitForURL("**/account/set-password");
  const newPassword = `${randomBytes(15).toString("base64url")}aA1`;
  await setPassword(page, newPassword);
  await page.context().clearCookies();

  await signIn(page, user.email, user.password);
  await expect(page.getByText("Sign-in failed. Check your email and password.")).toBeVisible();
  await signIn(page, user.email, newPassword);
  await page.waitForURL("**/dashboard");

  // The link works only once.
  await page.context().clearCookies();
  await page.goto(link);
  await page.waitForURL((url) => url.pathname === "/login" && url.searchParams.get("link") === "invalid");
  await expect(page.getByText("That email link has expired or was already used.")).toBeVisible();
});

test("with two-factor login, the code is required before the new password is saved", async ({ page }) => {
  const user = await createUser(stack, "reset-mfa", runId);
  created.push(user);
  const secret = await enrolTotp(stack, user);
  await requestReset(page, user.email);

  await page.goto(await resetLink(user.email));
  await page.waitForURL((url) => url.pathname === "/mfa" && url.searchParams.get("next") === "/account/set-password");
  await page.getByLabel("Code").fill(totp(secret));
  await page.getByRole("button", { name: "Verify" }).click();
  await page.waitForURL("**/account/set-password");
  const newPassword = `${randomBytes(15).toString("base64url")}bB2`;
  await setPassword(page, newPassword);
  await page.context().clearCookies();

  await signIn(page, user.email, newPassword);
  await page.waitForURL("**/mfa");
});

test("an unknown address gets the same answer and no email", async ({ page }) => {
  const email = `e2e.nobody.${runId}@example.com`;
  await requestReset(page, email);
  await new Promise((resolve) => setTimeout(resolve, 1_500));
  const search = await fetch(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:"${email}"`)}`);
  expect(((await search.json()) as { messages: unknown[] }).messages).toHaveLength(0);
});

test("credentials never travel in the address, even before the page's script has loaded", async ({ browser }) => {
  // Phase 6H (ZAP baseline): a form submitted without JavaScript used GET, putting the email and
  // password into the URL (browser history, proxy logs). The forms now use POST.
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  for (const path of ["/login", "/forgot-password"]) {
    await page.goto(path);
    await expect(page.locator("form.form")).toHaveAttribute("method", "post");
  }
  await page.goto("/login");
  await page.getByLabel("Email").fill("nobody@example.com");
  await page.getByLabel("Password").fill("Not-a-real-password-123");
  await page.getByLabel("Password").press("Enter"); // a native submit, as a person would
  await page.waitForLoadState("load");
  expect(page.url()).not.toContain("password");
  expect(page.url()).not.toContain("nobody");
  await context.close();
});
