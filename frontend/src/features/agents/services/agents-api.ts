import { inWorkspace, jsonBody, query, request, type Page } from "@/lib/api/client";

import type { AgentValues } from "../schemas";
import type { Agent, Tool } from "../types";

export const agentsApi = {
  tools: (workspaceId: string) => request<Tool[]>(inWorkspace(workspaceId, "tools")),
  list: (workspaceId: string, params: { includeArchived?: boolean; limit?: number; offset?: number } = {}) =>
    request<Page<Agent>>(
      inWorkspace(
        workspaceId,
        `agents${query({ include_archived: params.includeArchived, limit: params.limit, offset: params.offset })}`,
      ),
    ),
  get: (workspaceId: string, agentId: string) =>
    request<Agent>(inWorkspace(workspaceId, `agents/${agentId}`)),
  create: (workspaceId: string, values: AgentValues) =>
    request<Agent>(inWorkspace(workspaceId, "agents"), jsonBody("POST", values)),
  update: (workspaceId: string, agentId: string, changes: Partial<AgentValues> & { is_active?: boolean }) =>
    request<Agent>(inWorkspace(workspaceId, `agents/${agentId}`), jsonBody("PATCH", changes)),
};
