import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { WORKSPACE_ID, jsonResponse, renderInWorkspace } from "@/test/workspace";

import { DecisionForm } from "./decision-form";

describe("DecisionForm", () => {
  it("tells members that a manager has to decide", () => {
    renderInWorkspace(<DecisionForm approvalId="ap1" onDecided={vi.fn()} />, "member");

    expect(screen.getByText(/waiting for a workspace owner or admin/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
  });

  it("sends the decision with the comment", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(jsonResponse({ id: "ap1" }));
    const onDecided = vi.fn();
    renderInWorkspace(<DecisionForm approvalId="ap1" onDecided={onDecided} />);

    await userEvent.type(screen.getByLabelText("Comment (optional)"), "Customer called already");
    await userEvent.click(screen.getByRole("button", { name: "Reject" }));

    expect(fetchMock).toHaveBeenCalledWith(
      `/api/backend/workspaces/${WORKSPACE_ID}/approvals/ap1/decision`,
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ decision: "reject", comment: "Customer called already" }),
      }),
    );
    expect(onDecided).toHaveBeenCalled();
  });

  it("shows the API error and stays open", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      jsonResponse({ error: { code: "already_decided", message: "This request was already approved" } }, 409),
    );
    const onDecided = vi.fn();
    renderInWorkspace(<DecisionForm approvalId="ap1" onDecided={onDecided} />);

    await userEvent.click(screen.getByRole("button", { name: "Approve" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("This request was already approved");
    expect(onDecided).not.toHaveBeenCalled();
  });
});
