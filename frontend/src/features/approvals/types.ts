import type { ApprovalBrief, ApprovalStatus, StepStatus, TaskBrief } from "@/features/tasks/types";

export interface Approval extends ApprovalBrief {
  created_at: string;
  task: TaskBrief;
  step: {
    id: string;
    tool_name: string | null;
    arguments: Record<string, unknown> | null;
    status: StepStatus;
  };
}

export type Decision = "approve" | "reject";
export type { ApprovalStatus };
