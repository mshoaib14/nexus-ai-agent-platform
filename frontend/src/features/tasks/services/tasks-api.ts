import { inWorkspace, jsonBody, query, request, type Page } from "@/lib/api/client";

import type { TaskValues } from "../schemas";
import type { TaskDetail, TaskStatus, TaskSummary } from "../types";

export const tasksApi = {
  list: (
    workspaceId: string,
    params: { status?: TaskStatus; agentId?: string; limit?: number; offset?: number } = {},
  ) =>
    request<Page<TaskSummary>>(
      inWorkspace(
        workspaceId,
        `tasks${query({ status: params.status, agent_id: params.agentId, limit: params.limit, offset: params.offset })}`,
      ),
    ),
  get: (workspaceId: string, taskId: string) =>
    request<TaskDetail>(inWorkspace(workspaceId, `tasks/${taskId}`)),
  submit: (workspaceId: string, values: TaskValues) =>
    request<TaskDetail>(inWorkspace(workspaceId, "tasks"), jsonBody("POST", values)),
  cancel: (workspaceId: string, taskId: string) =>
    request<TaskDetail>(inWorkspace(workspaceId, `tasks/${taskId}/cancel`), { method: "POST" }),
  rerun: (workspaceId: string, taskId: string) =>
    request<TaskDetail>(inWorkspace(workspaceId, `tasks/${taskId}/rerun`), { method: "POST" }),
};
