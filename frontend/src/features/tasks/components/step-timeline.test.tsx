import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { Tool } from "@/features/agents/types";
import { renderInWorkspace } from "@/test/workspace";

import type { Step } from "../types";
import { StepTimeline } from "./step-timeline";

const BASE: Omit<Step, "id" | "position" | "kind" | "status"> = {
  content: null,
  tool_name: null,
  arguments: null,
  output: null,
  error: null,
  duration_ms: null,
  created_at: "2026-12-07T09:00:00Z",
  finished_at: null,
  approval: null,
};

const STEPS: Step[] = [
  {
    ...BASE,
    id: "s1",
    position: 1,
    kind: "assistant_message",
    status: "done",
    content: "Logging the issue.",
  },
  {
    ...BASE,
    id: "s2",
    position: 2,
    kind: "tool_call",
    status: "succeeded",
    tool_name: "log_issue",
    arguments: { title: "Charged twice" },
    output: { issue_id: "i1" },
    duration_ms: 12,
  },
  {
    ...BASE,
    id: "s3",
    position: 3,
    kind: "tool_call",
    status: "failed",
    tool_name: "create_follow_up",
    error: "Invalid arguments. priority: Input should be 'low'",
  },
  {
    ...BASE,
    id: "s4",
    position: 4,
    kind: "tool_call",
    status: "awaiting_approval",
    tool_name: "notify_team",
    arguments: { message: "Chargeback threat", urgency: "critical" },
    approval: { id: "ap1", status: "pending", comment: null, decided_by: null, decided_at: null },
  },
];

const TOOLS = new Map<string, Tool>([
  [
    "log_issue",
    { name: "log_issue", title: "Log an issue", description: "", requires_approval: false, parameters: {} },
  ],
]);

describe("StepTimeline", () => {
  it("shows messages, tool calls, results, errors and pending approvals in order", () => {
    renderInWorkspace(<StepTimeline steps={STEPS} tools={TOOLS} onDecided={vi.fn()} />);

    const items = within(screen.getByRole("list", { name: "Execution steps" })).getAllByRole("listitem");
    expect(items).toHaveLength(4);
    expect(items[0]).toHaveTextContent("Logging the issue.");
    expect(items[1]).toHaveTextContent("Log an issue");
    expect(items[1]).toHaveTextContent("Succeeded");
    expect(items[1]).toHaveTextContent('"issue_id": "i1"');
    expect(items[2]).toHaveTextContent("Invalid arguments. priority");
    expect(within(items[3]).getByText("Waiting for approval")).toBeInTheDocument();
    expect(within(items[3]).getByRole("button", { name: "Approve" })).toBeInTheDocument();
  });

  it("shows who decided an approval", () => {
    const decided: Step = {
      ...STEPS[3],
      status: "rejected",
      approval: {
        id: "ap1",
        status: "rejected",
        comment: "Handled by phone",
        decided_by: { id: "u1", full_name: "Ben Ortiz" },
        decided_at: "2026-12-07T09:05:00Z",
      },
    };
    renderInWorkspace(<StepTimeline steps={[decided]} tools={TOOLS} onDecided={vi.fn()} />);

    expect(screen.getByText(/Ben Ortiz/)).toHaveTextContent("Handled by phone");
    expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
  });
});
