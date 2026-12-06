import { backend, jsonBody, request } from "@/lib/api/client";

import type { Member, Profile, Role, SystemInfo, Workspace } from "../types";

export const workspacesApi = {
  me: () => request<Profile>(backend("auth/me")),
  systemInfo: () => request<SystemInfo>(backend("system/info")),
  get: (workspaceId: string) => request<Workspace>(backend(`workspaces/${workspaceId}`)),
  create: (name: string) => request<Workspace>(backend("workspaces"), jsonBody("POST", { name })),
  update: (workspaceId: string, changes: { name?: string; team_webhook_url?: string }) =>
    request<Workspace>(backend(`workspaces/${workspaceId}`), jsonBody("PATCH", changes)),
  members: (workspaceId: string) => request<Member[]>(backend(`workspaces/${workspaceId}/members`)),
  addMember: (workspaceId: string, email: string, role: Exclude<Role, "owner">) =>
    request<Member>(backend(`workspaces/${workspaceId}/members`), jsonBody("POST", { email, role })),
  removeMember: (workspaceId: string, memberId: string) =>
    request<void>(backend(`workspaces/${workspaceId}/members/${memberId}`), { method: "DELETE" }),
};
