"use client";

import { useState } from "react";

import { ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/form";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { usePolling } from "@/hooks/use-polling";
import { useResource } from "@/hooks/use-resource";

import { tasksApi } from "../services/tasks-api";
import { PROGRESSING_STATUSES, TASK_STATUSES, type TaskStatus } from "../types";
import { taskStatusLabel } from "./status-badges";
import { TaskList } from "./task-list";

const PAGE_SIZE = 20;
const POLL_INTERVAL_MS = 3000;

export function TasksView() {
  const { workspaceId } = useWorkspace();
  const [offset, setOffset] = useState(0);
  const [status, setStatus] = useState<TaskStatus | "">("");
  const tasks = useResource(`tasks:${workspaceId}:${status}:${offset}`, () =>
    tasksApi.list(workspaceId, { status: status || undefined, limit: PAGE_SIZE, offset }),
  );
  const anyInProgress = tasks.data?.items.some((task) => PROGRESSING_STATUSES.includes(task.status)) ?? false;
  usePolling(anyInProgress, () => void tasks.reload(), POLL_INTERVAL_MS);

  return (
    <>
      <PageHeader
        title="Tasks"
        description="Every agent run, with its status and full step history."
        actions={<ButtonLink href="/tasks/new">New task</ButtonLink>}
      />
      <div className="mb-4 w-full sm:w-56">
        <Select
          aria-label="Filter by status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as TaskStatus | "");
            setOffset(0);
          }}
        >
          <option value="">All statuses</option>
          {TASK_STATUSES.map((value) => (
            <option key={value} value={value}>
              {taskStatusLabel(value)}
            </option>
          ))}
        </Select>
      </div>
      <Card>
        {tasks.loading ? (
          <LoadingState label="Loading tasks…" />
        ) : tasks.error || !tasks.data ? (
          <ErrorState message={tasks.error ?? "Could not load tasks."} onRetry={tasks.reload} />
        ) : tasks.data.items.length === 0 ? (
          <EmptyState
            title={status ? "No tasks with this status" : "No tasks yet"}
            description={
              status
                ? "Try another status filter."
                : "Submit customer complaints or support notes to an agent to start a run."
            }
            action={!status && <ButtonLink href="/tasks/new">New task</ButtonLink>}
          />
        ) : (
          <>
            <TaskList tasks={tasks.data.items} />
            <Pagination total={tasks.data.total} limit={PAGE_SIZE} offset={offset} onChange={setOffset} />
          </>
        )}
      </Card>
    </>
  );
}
