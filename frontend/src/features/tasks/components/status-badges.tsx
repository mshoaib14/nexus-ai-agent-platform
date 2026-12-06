import { Badge, type Tone } from "@/components/ui/badge";
import type { ApprovalStatus, StepStatus, TaskStatus } from "@/features/tasks/types";

const TASK: Record<TaskStatus, { tone: Tone; label: string }> = {
  queued: { tone: "neutral", label: "Queued" },
  running: { tone: "accent", label: "Running" },
  awaiting_approval: { tone: "warning", label: "Needs approval" },
  completed: { tone: "success", label: "Completed" },
  failed: { tone: "danger", label: "Failed" },
  cancelled: { tone: "neutral", label: "Cancelled" },
};

export function taskStatusLabel(status: TaskStatus): string {
  return TASK[status].label;
}

export function TaskStatusBadge({ status }: { status: TaskStatus }) {
  return <Badge tone={TASK[status].tone}>{TASK[status].label}</Badge>;
}

const STEP: Record<StepStatus, { tone: Tone; label: string }> = {
  done: { tone: "neutral", label: "Done" },
  awaiting_approval: { tone: "warning", label: "Waiting for approval" },
  rejected: { tone: "danger", label: "Rejected" },
  succeeded: { tone: "success", label: "Succeeded" },
  failed: { tone: "danger", label: "Failed" },
  cancelled: { tone: "neutral", label: "Cancelled" },
};

export function StepStatusBadge({ status }: { status: StepStatus }) {
  return <Badge tone={STEP[status].tone}>{STEP[status].label}</Badge>;
}

const APPROVAL: Record<ApprovalStatus, { tone: Tone; label: string }> = {
  pending: { tone: "warning", label: "Pending" },
  approved: { tone: "success", label: "Approved" },
  rejected: { tone: "danger", label: "Rejected" },
  cancelled: { tone: "neutral", label: "Cancelled" },
};

export function ApprovalStatusBadge({ status }: { status: ApprovalStatus }) {
  return <Badge tone={APPROVAL[status].tone}>{APPROVAL[status].label}</Badge>;
}
