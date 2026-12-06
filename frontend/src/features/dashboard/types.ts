import type { Urgency } from "@/features/support/types";
import type { TaskStatus, TaskSummary } from "@/features/tasks/types";

export interface Dashboard {
  period_days: number;
  tasks_by_status: Record<TaskStatus, number>;
  pending_approvals: number;
  open_issues_by_urgency: Record<Urgency, number>;
  follow_ups: { open: number; overdue: number };
  active_agents: number;
  recent_tasks: TaskSummary[];
}
