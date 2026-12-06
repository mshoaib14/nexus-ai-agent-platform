import { inWorkspace, jsonBody, query, request, type Page } from "@/lib/api/client";

import type { Approval, ApprovalStatus, Decision } from "../types";

export const approvalsApi = {
  list: (workspaceId: string, params: { status?: ApprovalStatus; limit?: number; offset?: number } = {}) =>
    request<Page<Approval>>(inWorkspace(workspaceId, `approvals${query(params)}`)),
  decide: (workspaceId: string, approvalId: string, decision: Decision, comment: string) =>
    request<Approval>(
      inWorkspace(workspaceId, `approvals/${approvalId}/decision`),
      jsonBody("POST", { decision, comment: comment || null }),
    ),
};
