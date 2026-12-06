export type Role = "owner" | "admin" | "member";

export interface Membership {
  workspace_id: string;
  workspace_name: string;
  role: Role;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  created_at: string;
}

export interface Profile extends User {
  memberships: Membership[];
}

export interface Workspace {
  id: string;
  name: string;
  team_webhook_url: string | null;
  created_at: string;
  role: Role;
}

export interface Member {
  id: string;
  role: Role;
  user: User;
  created_at: string;
}

export interface SystemInfo {
  ai_provider: string;
  ai_model: string;
  uses_language_model: boolean;
  max_agent_steps: number;
  max_task_input_chars: number;
}

export const MANAGER_ROLES: readonly Role[] = ["owner", "admin"];
