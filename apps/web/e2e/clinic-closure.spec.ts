/**
 * ADR-046: an MFA platform admin downloads a clinic's data export (streamed through the dashboard)
 * and closes the clinic, which needs the clinic's exact name and shows the deletion date.
 */
import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { totp, type E2EFixtures } from "./fixtures";

const fx = (): E2EFixtures => JSON.parse(process.env.E2E_FIXTURES ?? "null");

test("platform admin exports a clinic, then closes it", async ({ page }) => {
  const { platformAdmin, runId } = fx();
  await page.goto("/login");
  await page.getByLabel("Email").fill(platformAdmin.email);
  await page.getByLabel("Password").fill(platformAdmin.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("**/mfa");
  await page.getByLabel("Code").fill(totp(platformAdmin.totpSecret));
  await page.getByRole("button", { name: "Verify" }).click();
  await page.waitForURL("**/dashboard");
  await page.goto("/platform");

  const name = `E2E Closing Clinic ${runId}`;
  const create = page.getByRole("region", { name: "Create a clinic" });
  await create.getByLabel("Clinic name (shown to patients)").fill(name);
  await create.getByLabel("Owner's email").fill(`e2e.closing-owner.${runId}@example.com`);
  await create.getByRole("button", { name: "Create clinic" }).click();
  await expect(create.getByRole("status")).toContainText(`${name} created.`);

  const clinic = page.getByRole("region", { name });
  await clinic.getByText("Data export and closing").click();

  // The export downloads as a ZIP file.
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    clinic.getByRole("link", { name: "Download data export (ZIP)" }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/^engage-export-[0-9a-f-]{36}-\d{8}\.zip$/);
  const bytes = await readFile(await download.path());
  expect(bytes.subarray(0, 2).toString()).toBe("PK");

  // Closing needs the exact name.
  page.on("dialog", (dialog) => dialog.accept());
  await clinic.getByLabel(/Type the clinic's name to confirm/).fill(`${name} typo`);
  await clinic.getByRole("button", { name: "Close clinic for good" }).click();
  await expect(clinic.getByRole("alert")).toContainText("Type the clinic's name exactly");

  await clinic.getByLabel(/Type the clinic's name to confirm/).fill(name);
  await clinic.getByRole("button", { name: "Close clinic for good" }).click();
  await expect(clinic).toContainText("Clinic closed");
  await expect(clinic).toContainText("Its data and files will be deleted on");
  await expect(clinic.getByRole("button", { name: "Delete now" })).toBeVisible();
});
