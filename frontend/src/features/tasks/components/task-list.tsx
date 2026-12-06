import Link from "next/link";

import { formatRelative } from "@/lib/format";

import type { TaskSummary } from "../types";
import { TaskStatusBadge } from "./status-badges";

/** Tasks as a list of links; used on the dashboard and the tasks page. */
export function TaskList({ tasks }: { tasks: TaskSummary[] }) {
  return (
    <ul className="divide-y divide-line">
      {tasks.map((task) => (
        <li key={task.id}>
          <Link
            href={`/tasks/${task.id}`}
            className="flex flex-col gap-2 px-5 py-3.5 transition-colors hover:bg-canvas sm:flex-row sm:items-center sm:justify-between"
          >
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-ink">{task.title}</p>
              <p className="mt-0.5 truncate text-xs text-ink-subtle">
                {task.agent.name}
                {task.created_by && ` · by ${task.created_by.full_name}`} · {formatRelative(task.created_at)}
              </p>
            </div>
            <TaskStatusBadge status={task.status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
