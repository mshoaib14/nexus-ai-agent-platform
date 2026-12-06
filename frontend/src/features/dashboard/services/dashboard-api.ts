import { inWorkspace, request } from "@/lib/api/client";

import type { Dashboard } from "../types";

export const dashboardApi = {
  get: (workspaceId: string) => request<Dashboard>(inWorkspace(workspaceId, "dashboard")),
};
