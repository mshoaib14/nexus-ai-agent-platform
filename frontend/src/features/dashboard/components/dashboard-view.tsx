"use client";

import { ButtonLink } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { StatCard } from "@/components/ui/stat-card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { UrgencyBadge } from "@/features/support/components/urgency-badge";
import { URGENCIES } from "@/features/support/types";
import { TaskList } from "@/features/tasks/components/task-list";
import { TaskStatusBadge } from "@/features/tasks/components/status-badges";
import { TASK_STATUSES } from "@/features/tasks/types";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { formatNumber, pluralize } from "@/lib/format";

import { dashboardApi } from "../services/dashboard-api";
import type { Dashboard } from "../types";

export function DashboardView() {
  const { workspaceId, membership } = useWorkspace();
  const dashboard = useResource(`dashboard:${workspaceId}`, () => dashboardApi.get(workspaceId));

  return (
    <>
      <PageHeader
        title="Dashboard"
        description={membership.workspace_name}
        actions={<ButtonLink href="/tasks/new">New task</ButtonLink>}
      />
      {dashboard.loading ? (
        <LoadingState label="Loading dashboard…" />
      ) : dashboard.error || !dashboard.data ? (
        <ErrorState message={dashboard.error ?? "Could not load the dashboard."} onRetry={dashboard.reload} />
      ) : (
        <Overview data={dashboard.data} />
      )}
    </>
  );
}

function Overview({ data }: { data: Dashboard }) {
  const { canManage } = useWorkspace();
  const openIssues = Object.values(data.open_issues_by_urgency).reduce((sum, count) => sum + count, 0);
  const tasksInPeriod = Object.values(data.tasks_by_status).reduce((sum, count) => sum + count, 0);

  return (
    <div className="space-y-6">
      {data.active_agents === 0 && (
        <Card>
          <EmptyState
            title="Set up your first agent"
            description="Agents follow your instructions and use the tools you allow. Create one, then give it a task."
            action={
              canManage ? (
                <ButtonLink href="/agents/new">Create an agent</ButtonLink>
              ) : (
                <p className="text-sm text-ink-subtle">Ask a workspace owner or admin to create one.</p>
              )
            }
          />
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Waiting for approval"
          value={data.pending_approvals}
          detail="Protected actions on hold"
          href="/approvals"
          highlight={data.pending_approvals > 0}
        />
        <StatCard
          label="Open issues"
          value={openIssues}
          detail={`${formatNumber(data.open_issues_by_urgency.critical)} critical`}
          href="/issues"
        />
        <StatCard
          label="Open follow-ups"
          value={data.follow_ups.open}
          detail={`${formatNumber(data.follow_ups.overdue)} overdue`}
          href="/follow-ups"
        />
        <StatCard label="Active agents" value={data.active_agents} href="/agents" />
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Recent tasks"
            action={
              <ButtonLink href="/tasks" variant="ghost" size="sm">
                View all
              </ButtonLink>
            }
          />
          {data.recent_tasks.length === 0 ? (
            <EmptyState
              title="No tasks yet"
              description="Submit customer complaints or support notes to an agent to start a run."
            />
          ) : (
            <TaskList tasks={data.recent_tasks} />
          )}
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader
              title="Task outcomes"
              description={`${pluralize(tasksInPeriod, "task")} in the last ${data.period_days} days`}
            />
            <dl className="divide-y divide-line">
              {TASK_STATUSES.map((status) => (
                <div key={status} className="flex items-center justify-between px-5 py-2.5">
                  <dt>
                    <TaskStatusBadge status={status} />
                  </dt>
                  <dd className="text-sm font-medium tabular-nums text-ink">
                    {formatNumber(data.tasks_by_status[status])}
                  </dd>
                </div>
              ))}
            </dl>
          </Card>
          <Card>
            <CardHeader title="Open issues by urgency" />
            <dl className="divide-y divide-line">
              {URGENCIES.map((urgency) => (
                <div key={urgency} className="flex items-center justify-between px-5 py-2.5">
                  <dt>
                    <UrgencyBadge urgency={urgency} />
                  </dt>
                  <dd className="text-sm font-medium tabular-nums text-ink">
                    {formatNumber(data.open_issues_by_urgency[urgency])}
                  </dd>
                </div>
              ))}
            </dl>
          </Card>
        </div>
      </div>
    </div>
  );
}
