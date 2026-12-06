import { describe, expect, it } from "vitest";
import { z } from "zod";

import { agentSchema } from "@/features/agents/schemas";
import { safeRedirectTarget } from "@/features/auth/components/auth-forms";
import { signupSchema } from "@/features/auth/schemas";
import { taskSchema } from "@/features/tasks/schemas";
import { webhookSchema } from "@/features/workspaces/schemas";

import { query } from "./api/client";
import { formatDay, formatDuration, humanize } from "./format";
import { validate } from "./validation";

describe("validate", () => {
  it("returns parsed data when valid", () => {
    expect(validate(z.object({ name: z.string().trim() }), { name: "  Ana " })).toEqual({
      ok: true,
      data: { name: "Ana" },
    });
  });

  it("keeps the first message per field", () => {
    const schema = z.object({ name: z.string().min(2, "Too short").max(1, "Too long") });
    expect(validate(schema, { name: "x" })).toEqual({ ok: false, errors: { name: "Too short" } });
  });
});

describe("schemas", () => {
  it("limits task input to the server's maximum", () => {
    const schema = taskSchema(10);
    const result = validate(schema, { agent_id: "a", title: "Inbox", input: "12345678901" });
    expect(result).toEqual({ ok: false, errors: { input: "Use at most 10 characters." } });
  });

  it("requires agent instructions of at least 20 characters", () => {
    const result = validate(agentSchema, {
      name: "Triage",
      description: "",
      instructions: "short",
      allowed_tools: [],
    });
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.errors.instructions).toMatch(/20 characters/);
  });

  it("accepts an empty webhook to remove it, and rejects non-URLs", () => {
    expect(validate(webhookSchema, { team_webhook_url: "" }).ok).toBe(true);
    expect(validate(webhookSchema, { team_webhook_url: "https://hooks.example.com/x" }).ok).toBe(true);
    expect(validate(webhookSchema, { team_webhook_url: "hooks.example.com" }).ok).toBe(false);
  });

  it("requires a 10 character password on signup", () => {
    const result = validate(signupSchema, {
      full_name: "Ana",
      email: "ana@example.com",
      password: "short",
      workspace_name: "Support",
    });
    expect(result).toEqual({ ok: false, errors: { password: "Use at least 10 characters." } });
  });
});

describe("format", () => {
  it("formats calendar dates without shifting the day", () => {
    expect(formatDay("2026-12-07")).toBe("Dec 7, 2026");
  });

  it.each([
    [250, "250 ms"],
    [1500, "1.5 s"],
    [125000, "2 min 5 s"],
  ])("formats %i ms as %s", (input, expected) => {
    expect(formatDuration(input)).toBe(expected);
  });

  it("humanizes enum values", () => {
    expect(humanize("awaiting_approval")).toBe("Awaiting approval");
  });
});

describe("query", () => {
  it("drops empty values", () => {
    expect(query({ status: "open", urgency: "", limit: 20, agent_id: undefined })).toBe(
      "?status=open&limit=20",
    );
    expect(query({})).toBe("");
  });
});

describe("safeRedirectTarget", () => {
  it.each([
    ["/tasks/abc", "/tasks/abc"],
    [null, "/dashboard"],
    ["https://evil.example", "/dashboard"],
    ["//evil.example", "/dashboard"],
    ["/\\evil.example", "/dashboard"],
  ])("maps %s to %s", (input, expected) => {
    expect(safeRedirectTarget(input)).toBe(expected);
  });
});
