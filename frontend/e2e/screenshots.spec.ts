import { expect, test, type Page } from "@playwright/test";

import {
  SINK_URL_FOR_BACKEND,
  createSupportAgent,
  setTeamWebhook,
  signUp,
  submitTask,
  uniqueEmail,
} from "./support";

// Captures the README screenshots from a real run. Skipped unless SCREENSHOTS=1.
test.skip(!process.env.SCREENSHOTS, "Set SCREENSHOTS=1 to capture README screenshots");

const OUT = "../docs/screenshots";
const VIEWPORTS = {
  desktop: { width: 1440, height: 1000 },
  tablet: { width: 820, height: 1180 },
  mobile: { width: 390, height: 844 },
};

async function shoot(page: Page, name: string, fullPage = false): Promise<void> {
  await page.waitForLoadState("networkidle");
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage });
}

test("README screenshots", async ({ page }) => {
  test.setTimeout(180_000);
  await page.setViewportSize(VIEWPORTS.desktop);
  await page.goto("/");
  await shoot(page, "landing", false);

  await signUp(page, "Lena Park", uniqueEmail("screens"), "Acme Support");
  await createSupportAgent(page, "Support triage");
  await page.getByRole("button", { name: "Edit" }).click();
  await shoot(page, "agent-form");

  await setTeamWebhook(page, SINK_URL_FOR_BACKEND);
  await submitTask(page, "Monday inbox");
  await expect(page.getByText("Needs approval").filter({ visible: true }).first()).toBeVisible();
  await shoot(page, "task-awaiting-approval");

  await page.getByRole("textbox", { name: "Comment (optional)" }).fill("Approved, Maria is a key account");
  await page.getByRole("button", { name: "Approve" }).click();
  await expect(page.getByText("Completed").filter({ visible: true }).first()).toBeVisible();
  await shoot(page, "task-completed");

  await page.getByRole("button", { name: "Run again" }).click();
  await expect(page.getByText("Needs approval").filter({ visible: true }).first()).toBeVisible();
  await page.goto("/approvals");
  await expect(page.getByText("Notify team channel").filter({ visible: true })).toBeVisible();
  await shoot(page, "approvals");

  await page.goto("/issues");
  await expect(
    page.getByText("Maria Lopez", { exact: false }).filter({ visible: true }).first(),
  ).toBeVisible();
  await shoot(page, "issues");
  await page.goto("/follow-ups");
  await shoot(page, "follow-ups");
  await page.goto("/dashboard");
  await expect(page.getByText("Recent tasks")).toBeVisible();
  await shoot(page, "dashboard");

  for (const [name, size] of Object.entries({ tablet: VIEWPORTS.tablet, mobile: VIEWPORTS.mobile })) {
    await page.setViewportSize(size);
    await page.goto("/dashboard");
    await expect(page.getByText("Recent tasks")).toBeVisible();
    await shoot(page, `dashboard-${name}`);
    await page.goto("/approvals");
    await expect(page.getByText("Notify team channel").filter({ visible: true })).toBeVisible();
    await shoot(page, `approvals-${name}`);
  }
});
