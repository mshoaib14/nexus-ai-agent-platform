import { render } from "@testing-library/react";
import type { ReactElement } from "react";

import {
  WorkspaceContext,
  type WorkspaceContextValue,
} from "@/features/workspaces/components/workspace-provider";
import type { Role } from "@/features/workspaces/types";

export const WORKSPACE_ID = "11111111-1111-4111-8111-111111111111";

export function workspaceValue(role: Role = "owner"): WorkspaceContextValue {
  const membership = { workspace_id: WORKSPACE_ID, workspace_name: "Support Team", role };
  return {
    profile: {
      id: "22222222-2222-4222-8222-222222222222",
      email: "ana@example.com",
      full_name: "Ana Diaz",
      created_at: "2026-12-01T10:00:00Z",
      memberships: [membership],
    },
    systemInfo: {
      ai_provider: "offline",
      ai_model: "rule-based-triage-v1",
      uses_language_model: false,
      max_agent_steps: 25,
      max_task_input_chars: 100,
    },
    membership,
    workspaceId: WORKSPACE_ID,
    canManage: role !== "member",
    setActiveWorkspace: () => undefined,
    refreshProfile: async () => undefined,
  };
}

/** Renders inside a workspace without loading one from the API. */
export function renderInWorkspace(ui: ReactElement, role: Role = "owner") {
  return render(<WorkspaceContext value={workspaceValue(role)}>{ui}</WorkspaceContext>);
}

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}
