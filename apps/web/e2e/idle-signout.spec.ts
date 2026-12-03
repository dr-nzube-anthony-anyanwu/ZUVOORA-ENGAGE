/**
 * ADR-047: a dashboard left unattended signs itself out (15 minutes; a warning one minute before).
 * The browser timer is tested with Playwright's clock; the server's own check with an old activity
 * cookie, as if the computer had slept with the tab open.
 */
import { expect, test } from "@playwright/test";
import type { E2EFixtures } from "./fixtures";

const fx = (): E2EFixtures => JSON.parse(process.env.E2E_FIXTURES ?? "null");

test("an idle dashboard warns, can be kept, then signs out", async ({ page }) => {
  const { ownerA } = fx();
  await page.clock.install();
  await page.goto("/login");
  await page.getByLabel("Email").fill(ownerA.email);
  await page.getByLabel("Password").fill(ownerA.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("**/dashboard");
  await expect(page.getByRole("heading", { name: "Your clinics" })).toBeVisible();

  await page.clock.fastForward("14:05");
  const warning = page.getByRole("alertdialog", { name: "Are you still there?" });
  await expect(warning).toBeVisible();
  await warning.getByRole("button", { name: "Stay signed in" }).click();
  await expect(warning).toBeHidden();

  await page.clock.fastForward("15:05");
  await page.waitForURL(/\/login\?reason=idle/);
  await expect(page.getByText(/You were signed out because there was no activity/)).toBeVisible();
  await page.goto("/dashboard");
  await page.waitForURL(/\/login/);  // the session is really gone
});

test("the server signs out a session whose last activity is too old", async ({ page, context }) => {
  const { ownerA } = fx();
  await page.goto("/login");
  await page.getByLabel("Email").fill(ownerA.email);
  await page.getByLabel("Password").fill(ownerA.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("**/dashboard");

  // Same name, host and path as the server's cookie, so it replaces it.
  await context.addCookies([{
    name: "engage_last_active", value: String(Date.now() - 20 * 60 * 1000),
    url: new URL("/", page.url()).toString(), httpOnly: true, sameSite: "Lax",
  }]);
  await page.goto("/dashboard");
  await page.waitForURL(/\/login\?reason=idle/);
  await page.goto("/dashboard");
  await page.waitForURL(/\/login$/);
});
