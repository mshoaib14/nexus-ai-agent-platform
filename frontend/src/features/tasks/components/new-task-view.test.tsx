import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { WORKSPACE_ID, jsonResponse, renderInWorkspace } from "@/test/workspace";

import { NewTaskView } from "./new-task-view";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
  useSearchParams: () => new URLSearchParams("agent=agent-2"),
}));

const AGENTS = {
  items: [
    { id: "agent-1", name: "Billing triage" },
    { id: "agent-2", name: "Support triage" },
  ],
  total: 2,
  limit: 100,
  offset: 0,
};

describe("NewTaskView", () => {
  it("validates the form before sending anything", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse(AGENTS));
    renderInWorkspace(<NewTaskView />);

    await userEvent.click(await screen.findByRole("button", { name: "Start task" }));

    expect(screen.getByText("Use at least 3 characters.")).toBeInTheDocument();
    expect(screen.getByText("Paste the complaints or notes the agent should work on.")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("preselects the agent from the link and opens the new task", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(jsonResponse(AGENTS))
      .mockResolvedValueOnce(jsonResponse({ id: "task-9" }, 202));
    renderInWorkspace(<NewTaskView />);

    expect(await screen.findByLabelText("Agent")).toHaveValue("agent-2");
    await userEvent.type(screen.getByLabelText("Title"), "Morning inbox");
    await userEvent.type(screen.getByLabelText("Input"), "From: Ana{Enter}Charged twice");
    await userEvent.click(screen.getByRole("button", { name: "Start task" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      `/api/backend/workspaces/${WORKSPACE_ID}/tasks`,
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          agent_id: "agent-2",
          title: "Morning inbox",
          input: "From: Ana\nCharged twice",
        }),
      }),
    );
    expect(push).toHaveBeenCalledWith("/tasks/task-9");
  });

  it("labels the offline planner and enforces the server's input limit", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse(AGENTS));
    renderInWorkspace(<NewTaskView />);

    expect(await screen.findByText(/offline rule-based planner/)).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Title"), "Too long");
    await userEvent.type(screen.getByLabelText("Input"), "x".repeat(101));
    await userEvent.click(screen.getByRole("button", { name: "Start task" }));

    expect(screen.getByText("Use at most 100 characters.")).toBeInTheDocument();
  });
});
