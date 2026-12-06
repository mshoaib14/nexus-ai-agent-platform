"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { Spinner } from "@/components/ui/spinner";
import { ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { agentsApi } from "@/features/agents/services/agents-api";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { usePolling } from "@/hooks/use-polling";
import { useResource } from "@/hooks/use-resource";
import { useSubmit } from "@/hooks/use-submit";
import { formatDateTime } from "@/lib/format";

import { tasksApi } from "../services/tasks-api";
import { PROGRESSING_STATUSES, type TaskDetail } from "../types";
import { TaskStatusBadge } from "./status-badges";
import { StepTimeline } from "./step-timeline";

const POLL_INTERVAL_MS = 1500;
const OFFLINE_PROVIDER = "offline";

export function TaskDetailView({ taskId }: { taskId: string }) {
  const { workspaceId } = useWorkspace();
  const task = useResource(`task:${workspaceId}:${taskId}`, () => tasksApi.get(workspaceId, taskId));
  const inProgress = task.data !== undefined && PROGRESSING_STATUSES.includes(task.data.status);
  usePolling(inProgress, () => void task.reload(), POLL_INTERVAL_MS);

  if (task.loading) return <LoadingState label="Loading task…" />;
  if (task.error || !task.data) {
    return <ErrorState message={task.error ?? "Could not load the task."} onRetry={task.reload} />;
  }
  return <TaskDetailContent task={task.data} reload={task.reload} onChange={task.setData} />;
}

interface ContentProps {
  task: TaskDetail;
  reload: () => Promise<void>;
  onChange: (task: TaskDetail) => void;
}

function TaskDetailContent({ task, reload, onChange }: ContentProps) {
  const router = useRouter();
  const { workspaceId, profile, canManage } = useWorkspace();
  const tools = useResource(`tools:${workspaceId}`, () => agentsApi.tools(workspaceId));
  const action = useSubmit();
  const [showInput, setShowInput] = useState(false);

  const canCancel =
    (task.status === "queued" || task.status === "awaiting_approval") &&
    (canManage || task.created_by?.id === profile.id);
  const finished = !PROGRESSING_STATUSES.includes(task.status) && task.status !== "awaiting_approval";
  const toolsByName = new Map(tools.data?.map((tool) => [tool.name, tool]) ?? []);

  return (
    <>
      <PageHeader
        title={task.title}
        eyebrow={
          <Link href="/tasks" className="hover:text-ink">
            Tasks
          </Link>
        }
        description={
          <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <TaskStatusBadge status={task.status} />
            <span>
              Agent{" "}
              <Link href={`/agents/${task.agent.id}`} className="font-medium text-ink hover:underline">
                {task.agent.name}
              </Link>
            </span>
            {task.created_by && <span>· by {task.created_by.full_name}</span>}
            <span>· {formatDateTime(task.created_at)}</span>
          </span>
        }
        actions={
          <>
            {canCancel && (
              <Button
                variant="secondary"
                loading={action.pending}
                onClick={() =>
                  void action.run(async () => onChange(await tasksApi.cancel(workspaceId, task.id)))
                }
              >
                Cancel task
              </Button>
            )}
            {finished && (
              <Button
                variant="secondary"
                loading={action.pending}
                onClick={() =>
                  void action.run(async () => {
                    const rerun = await tasksApi.rerun(workspaceId, task.id);
                    router.push(`/tasks/${rerun.id}`);
                  })
                }
              >
                Run again
              </Button>
            )}
          </>
        }
      />

      {action.error && (
        <Notice tone="danger" className="mb-6">
          {action.error}
        </Notice>
      )}
      <StatusNotice task={task} />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {task.result && (
            <Card>
              <CardHeader
                title="Result"
                description={
                  task.provider === OFFLINE_PROVIDER
                    ? "Written by the offline rule-based planner, not a language model."
                    : undefined
                }
              />
              <p className="whitespace-pre-wrap p-5 text-sm leading-6 text-ink">{task.result}</p>
            </Card>
          )}
          <section aria-labelledby="steps-heading">
            <h2 id="steps-heading" className="mb-3 text-base font-semibold text-ink">
              Execution steps
            </h2>
            {task.steps.length === 0 ? (
              <Card className="p-5 text-sm text-ink-muted">
                {PROGRESSING_STATUSES.includes(task.status)
                  ? "The agent has not taken a step yet."
                  : "This run has no steps."}
              </Card>
            ) : (
              <StepTimeline steps={task.steps} tools={toolsByName} onDecided={() => void reload()} />
            )}
          </section>
        </div>

        <Card className="h-fit">
          <CardHeader title="Run details" />
          <dl className="space-y-3 p-5 text-sm">
            <Detail label="Provider" value={task.provider ?? "Not started"} />
            <Detail label="Model" value={task.model ?? "Not started"} mono />
            <Detail label="Started" value={task.started_at ? formatDateTime(task.started_at) : "Not yet"} />
            <Detail
              label="Finished"
              value={task.finished_at ? formatDateTime(task.finished_at) : "Not yet"}
            />
          </dl>
          <div className="border-t border-line p-5">
            <Button variant="ghost" size="sm" onClick={() => setShowInput((value) => !value)}>
              {showInput ? "Hide task input" : "Show task input"}
            </Button>
            {showInput && (
              <pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded-md bg-canvas p-3 text-xs leading-5 text-ink">
                {task.input}
              </pre>
            )}
          </div>
        </Card>
      </div>
    </>
  );
}

function StatusNotice({ task }: { task: TaskDetail }) {
  if (PROGRESSING_STATUSES.includes(task.status)) {
    return (
      <Notice className="mb-6">
        <span className="flex items-center gap-2">
          <Spinner className="size-4" />
          {task.status === "queued"
            ? "Waiting to start…"
            : "The agent is working. This page updates on its own."}
        </span>
      </Notice>
    );
  }
  if (task.status === "awaiting_approval") {
    return (
      <Notice tone="warning" className="mb-6">
        The agent wants to take a protected action. The run continues once it is approved or rejected below.
      </Notice>
    );
  }
  if (task.status === "failed" && task.error) {
    return (
      <Notice tone="danger" className="mb-6">
        {task.error}
      </Notice>
    );
  }
  if (task.status === "cancelled") {
    return (
      <Notice tone="warning" className="mb-6">
        This task was cancelled.
      </Notice>
    );
  }
  return null;
}

function Detail({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="text-ink-subtle">{label}</dt>
      <dd className={mono ? "truncate font-mono text-xs text-ink" : "text-right text-ink"}>{value}</dd>
    </div>
  );
}
