export type TaskStatus = "queued" | "running" | "awaiting_approval" | "completed" | "failed" | "cancelled";
export type StepKind = "assistant_message" | "tool_call";
export type StepStatus = "done" | "awaiting_approval" | "rejected" | "succeeded" | "failed" | "cancelled";
export type ApprovalStatus = "pending" | "approved" | "rejected" | "cancelled";

export const TASK_STATUSES: readonly TaskStatus[] = [
  "queued",
  "running",
  "awaiting_approval",
  "completed",
  "failed",
  "cancelled",
];
/** Statuses that can still change without anyone acting on the task. */
export const PROGRESSING_STATUSES: readonly TaskStatus[] = ["queued", "running"];

export interface UserBrief {
  id: string;
  full_name: string;
}

export interface AgentBrief {
  id: string;
  name: string;
}

export interface TaskBrief {
  id: string;
  title: string;
  status: TaskStatus;
  agent: AgentBrief;
}

export interface TaskSummary extends TaskBrief {
  provider: string | null;
  model: string | null;
  error: string | null;
  created_by: UserBrief | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface ApprovalBrief {
  id: string;
  status: ApprovalStatus;
  comment: string | null;
  decided_by: UserBrief | null;
  decided_at: string | null;
}

export interface Step {
  id: string;
  position: number;
  kind: StepKind;
  status: StepStatus;
  content: string | null;
  tool_name: string | null;
  arguments: Record<string, unknown> | null;
  output: Record<string, unknown> | null;
  error: string | null;
  duration_ms: number | null;
  created_at: string;
  finished_at: string | null;
  approval: ApprovalBrief | null;
}

export interface TaskDetail extends TaskSummary {
  input: string;
  result: string | null;
  steps: Step[];
}
