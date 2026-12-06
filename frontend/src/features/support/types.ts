export type Urgency = "low" | "normal" | "high" | "critical";
export type IssueCategory = "billing" | "delivery" | "product" | "account" | "other";
export type IssueStatus = "open" | "resolved";
export type FollowUpStatus = "open" | "done";

export const URGENCIES: readonly Urgency[] = ["critical", "high", "normal", "low"];

export interface Issue {
  id: string;
  task_id: string | null;
  title: string;
  summary: string;
  category: IssueCategory;
  urgency: Urgency;
  customer_name: string | null;
  status: IssueStatus;
  created_at: string;
  updated_at: string;
}

export interface FollowUp {
  id: string;
  task_id: string | null;
  issue: { id: string; title: string; status: IssueStatus } | null;
  title: string;
  details: string | null;
  priority: Urgency;
  due_date: string | null;
  status: FollowUpStatus;
  is_overdue: boolean;
  created_at: string;
  updated_at: string;
}
