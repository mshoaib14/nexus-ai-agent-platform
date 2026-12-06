import { expect, test, type Page } from "@playwright/test";

import {
  SINK_URL,
  SINK_URL_FOR_BACKEND,
  createSupportAgent,
  setTeamWebhook,
  signIn,
  signUp,
  submitTask,
  uniqueEmail,
} from "./support";

/** Next.js keeps recently visited pages mounted but hidden; match only what is on screen. */
function visibleText(page: Page, text: string | RegExp) {
  return page.getByText(text).filter({ visible: true });
}

async function sinkMessages(page: Page): Promise<{ payload: { text: string; task_id: string } }[]> {
  const response = await page.request.get(`${SINK_URL}/messages`);
  return response.json();
}

test("a support lead triages an inbox, approves one alert and rejects another", async ({ page }) => {
  const email = uniqueEmail("lead");

  // Register, sign out, sign back in.
  await signUp(page, "Lena Park", email, "Acme Support");
  await expect(page.getByText("Set up your first agent")).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).first().click();
  await expect(page).toHaveURL(/\/login$/);
  await signIn(page, email);

  // Create an agent and configure its tools.
  await createSupportAgent(page, "Support triage");
  await expect(visibleText(page, "Search open issues")).toBeVisible();
  await expect(visibleText(page, "Notify team channel")).toBeVisible();
  await setTeamWebhook(page, SINK_URL_FOR_BACKEND);

  // Submit a task and watch it run until it needs a decision.
  await submitTask(page, "Monday inbox");
  await expect(visibleText(page, "Needs approval").first()).toBeVisible();
  const steps = page.getByRole("list", { name: "Execution steps" });
  await expect(steps.getByText("Log support issue").first()).toBeVisible();
  await expect(steps.getByText("Succeeded").first()).toBeVisible();
  await expect(steps.getByText("Waiting for approval")).toBeVisible();
  await expect(steps).toContainText('"urgency": "critical"');

  // Approve from the task page: the alert is delivered and the run finishes.
  const taskUrl = page.url();
  const taskId = taskUrl.split("/").pop()!;
  await page.getByRole("textbox", { name: "Comment (optional)" }).fill("Go ahead");
  await page.getByRole("button", { name: "Approve" }).click();
  await expect(visibleText(page, "Completed").first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "Result" })).toBeVisible();
  await expect(page.getByText("Triaged 3 complaint(s); 2 need a fast response.").first()).toBeVisible();
  await expect(steps.getByText(/Lena Park/)).toContainText("Go ahead");
  const delivered = await sinkMessages(page);
  expect(delivered.some((m) => m.payload.task_id === taskId && m.payload.text.startsWith("[CRITICAL]"))).toBe(
    true,
  );

  // Run the same inbox again and reject the alert from the approvals page.
  await page.getByRole("button", { name: "Run again" }).click();
  await expect(visibleText(page, "Needs approval").first()).toBeVisible();
  const secondTaskId = page.url().split("/").pop()!;
  await page.getByRole("link", { name: "Approvals" }).first().click();
  await expect(visibleText(page, "Notify team channel")).toBeVisible();
  await page.getByRole("textbox", { name: "Comment (optional)" }).fill("Already called her");
  await page.getByRole("button", { name: "Reject" }).filter({ visible: true }).click();
  await expect(page.getByText("Nothing waiting for approval")).toBeVisible();
  await page.goto(`/tasks/${secondTaskId}`);
  await expect(visibleText(page, "Completed").first()).toBeVisible();
  await expect(page.getByText(/the team alert was rejected by a reviewer/).first()).toBeVisible();
  expect((await sinkMessages(page)).some((m) => m.payload.task_id === secondTaskId)).toBe(false);

  // The records the runs created: the second run reused the existing issues.
  await page.goto("/issues");
  for (const customer of ["Maria Lopez", "Tom Reed", "Priya Shah"]) {
    await expect(visibleText(page, new RegExp(customer))).toHaveCount(1);
  }
  const resolve = page.getByRole("button", { name: "Resolve" }).filter({ visible: true });
  await resolve.first().click();
  await expect(resolve).toHaveCount(2);

  // Each run plans its own replies: two follow-ups per run (critical and high).
  await page.goto("/follow-ups");
  const markDone = page.getByRole("button", { name: "Mark done" }).filter({ visible: true });
  await expect(markDone).toHaveCount(4);
  await markDone.first().click();
  await expect(markDone).toHaveCount(3);

  // History and dashboard reflect it all.
  await page.goto("/tasks");
  await expect(page.getByRole("link", { name: /Monday inbox/ }).filter({ visible: true })).toHaveCount(2);
  await page.goto("/dashboard");
  await expect(page.getByRole("link", { name: /Open issues\s*2/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /Open follow-ups\s*3/ })).toBeVisible();
  await expect(page.getByRole("link", { name: /Waiting for approval\s*0/ })).toBeVisible();
});

test("members can run tasks but only managers decide on approvals", async ({ browser }) => {
  const ownerEmail = uniqueEmail("owner");
  const memberEmail = uniqueEmail("member");
  const memberPage = await (await browser.newContext()).newPage();
  await signUp(memberPage, "Sam Member", memberEmail, "Sam's own team");

  const ownerPage = await (await browser.newContext()).newPage();
  await signUp(ownerPage, "Olga Owner", ownerEmail, "Shared Support");
  await createSupportAgent(ownerPage, "Triage");
  await ownerPage.goto("/settings");
  await ownerPage.getByLabel("E-mail", { exact: true }).fill(memberEmail);
  await ownerPage.getByRole("button", { name: "Add member" }).click();
  await expect(ownerPage.getByText("Member added.")).toBeVisible();

  await memberPage.reload();
  await memberPage.getByLabel("Workspace").selectOption({ label: "Shared Support" });
  await expect(memberPage.getByRole("link", { name: "New agent" })).toHaveCount(0);
  await submitTask(memberPage, "Member inbox");
  await expect(visibleText(memberPage, "Needs approval").first()).toBeVisible();
  await expect(memberPage.getByText(/Waiting for a workspace owner or admin/)).toBeVisible();
  await expect(memberPage.getByRole("button", { name: "Approve" })).toHaveCount(0);

  await ownerPage.goto("/approvals");
  await expect(ownerPage.getByRole("link", { name: "Member inbox" })).toBeVisible();
});
