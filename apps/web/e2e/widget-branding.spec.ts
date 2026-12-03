/**
 * ADR-047: a clinic owner brands the chat (colour and logo) and patients see it on the website;
 * the standard look comes back afterwards so other tests see the default button.
 */
import { deflateSync } from "node:zlib";
import { expect, test, type Page } from "@playwright/test";
import type { E2EFixtures } from "./fixtures";

const fx = (): E2EFixtures => JSON.parse(process.env.E2E_FIXTURES ?? "null");

async function signIn(page: Page, user: { email: string; password: string }) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(user.email);
  await page.getByLabel("Password").fill(user.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("**/dashboard");
}

/** A tiny valid 64x64 teal PNG built in memory (no fixture file needed). */
function tealPng(): Buffer {
  const crcTable = Array.from({ length: 256 }, (_, n) => {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    return c >>> 0;
  });
  const crc = (buf: Buffer) => {
    let c = 0xffffffff;
    for (const byte of buf) c = crcTable[(c ^ byte) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };
  const chunk = (type: string, data: Buffer) => {
    const length = Buffer.alloc(4);
    length.writeUInt32BE(data.length);
    const body = Buffer.concat([Buffer.from(type, "ascii"), data]);
    const sum = Buffer.alloc(4);
    sum.writeUInt32BE(crc(body));
    return Buffer.concat([length, body, sum]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(64, 0);
  header.writeUInt32BE(64, 4);
  header[8] = 8;  // bit depth
  header[9] = 2;  // RGB
  const row = Buffer.concat([Buffer.from([0]), Buffer.alloc(64 * 3, Buffer.from([14, 110, 112]))]);
  const pixels = deflateSync(Buffer.concat(Array.from({ length: 64 }, () => row)));
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", header), chunk("IDAT", pixels), chunk("IEND", Buffer.alloc(0)),
  ]);
}

test("an owner brands the chat and patients see it", async ({ page }) => {
  const { tenantA, ownerA, widgetKey, clinicSite } = fx();
  await signIn(page, ownerA);
  await page.goto(`/clinics/${tenantA}/widget`);
  const look = page.getByRole("region", { name: "Look and feel" });

  // An unreadable colour is refused with a readable shade offered.
  const colour = look.getByLabel("Brand colour");
  const pick = (value: string) => colour.evaluate((el, v) => {
    const input = el as HTMLInputElement;
    input.value = v;
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }, value);
  await pick("#ff0000");
  await look.getByRole("button", { name: "Save colour and button text" }).click();
  await expect(look.getByRole("alert")).toContainText("for example #ec0000");

  await pick("#0e6e70");
  await look.getByRole("button", { name: "Save colour and button text" }).click();
  await expect(look.getByText(/Look saved/)).toBeVisible();
  await look.getByLabel("Logo").setInputFiles({ name: "logo.png", mimeType: "image/png", buffer: tealPng() });
  await look.getByRole("button", { name: "Upload logo" }).click();
  await expect(look.getByText("Logo saved.")).toBeVisible();

  const patient = await page.context().browser()!.newContext();
  const site = await patient.newPage();
  await site.goto(`http://${clinicSite}:4180/?key=${widgetKey}`);
  const launcher = site.getByRole("button", { name: "Chat with us" });
  await expect(launcher).toHaveCSS("background-color", "rgb(14, 110, 112)");
  await launcher.click();
  const chat = site.frameLocator('iframe[title="Clinic chat assistant"]');
  await expect(chat.locator(".head")).toHaveCSS("background-color", "rgb(14, 110, 112)");
  await expect(chat.locator("img.logo")).toHaveAttribute("src", /^data:image\/png;base64,/);
  await patient.close();

  // Back to the standard look ("Remove logo" asks for confirmation first).
  page.on("dialog", (dialog) => dialog.accept());
  // (Each button disappears once its job is done, so the preview is the confirmation.)
  await look.getByRole("button", { name: "Remove logo" }).click();
  await expect(look.locator(".widget-preview-logo")).toHaveCount(0);
  await look.getByRole("button", { name: "Use the standard colours" }).click();
  await expect(look.locator(".widget-preview-head")).toHaveCSS("background-color", "rgb(11, 34, 88)");
});
