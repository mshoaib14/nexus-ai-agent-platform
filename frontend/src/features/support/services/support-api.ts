import { inWorkspace, jsonBody, query, request, type Page } from "@/lib/api/client";

import type { FollowUp, FollowUpStatus, Issue, IssueStatus, Urgency } from "../types";

export const supportApi = {
  issues: (
    workspaceId: string,
    params: { status?: IssueStatus; urgency?: Urgency; limit?: number; offset?: number } = {},
  ) => request<Page<Issue>>(inWorkspace(workspaceId, `issues${query(params)}`)),
  setIssueStatus: (workspaceId: string, issueId: string, status: IssueStatus) =>
    request<Issue>(inWorkspace(workspaceId, `issues/${issueId}`), jsonBody("PATCH", { status })),
  followUps: (
    workspaceId: string,
    params: { status?: FollowUpStatus; limit?: number; offset?: number } = {},
  ) => request<Page<FollowUp>>(inWorkspace(workspaceId, `follow-ups${query(params)}`)),
  setFollowUpStatus: (workspaceId: string, followUpId: string, status: FollowUpStatus) =>
    request<FollowUp>(inWorkspace(workspaceId, `follow-ups/${followUpId}`), jsonBody("PATCH", { status })),
};
