import { expect, type Page } from "@playwright/test";

export const PASSWORD = "correct-horse-42";
/** Where the backend container reaches the webhook sink, and where the test reads it. */
export const SINK_URL_FOR_BACKEND =
  process.env.E2E_SINK_URL_FOR_BACKEND ?? "http://webhook-sink:8080/hooks/team";
export const SINK_URL = process.env.E2E_SINK_URL ?? "http://localhost:8080";

export const INBOX = `From: Maria Lopez
I was charged twice for order 1042 and nobody answers my emails. I will file a chargeback with my bank.

From: Tom Reed
My parcel is still not delivered after two weeks. This is urgent.

From: Priya Shah
Just a question: can I change the email address on my account?`;

export function uniqueEmail(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`;
}

export async function signUp(page: Page, name: string, email: string, workspace: string): Promise<void> {
  await page.goto("/signup");
  await page.getByLabel("Full name").fill(name);
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByLabel("Workspace name").fill(workspace);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

export async function signIn(page: Page, email: string): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

export async function createSupportAgent(page: Page, name: string): Promise<void> {
  await page.goto("/agents/new");
  await page.getByLabel("Name").fill(name);
  await page.getByRole("button", { name: "Start from the support triage template" }).click();
  for (const tool of [
    "Search open issues",
    "Log support issue",
    "Create follow-up task",
    "Notify team channel",
  ]) {
    await page.getByRole("checkbox", { name: new RegExp(tool) }).check();
  }
  await page.getByRole("button", { name: "Create agent" }).click();
  await expect(page.getByRole("heading", { name })).toBeVisible();
}

export async function setTeamWebhook(page: Page, url: string): Promise<void> {
  await page.goto("/settings");
  await page.getByLabel("Incoming webhook URL").fill(url);
  await page.getByRole("button", { name: "Save webhook" }).click();
  await expect(page.getByText("Team channel saved.")).toBeVisible();
}

export async function submitTask(page: Page, title: string, input = INBOX): Promise<void> {
  await page.goto("/tasks/new");
  await page.getByLabel("Title").fill(title);
  await page.getByLabel("Input").fill(input);
  await page.getByRole("button", { name: "Start task" }).click();
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
}
