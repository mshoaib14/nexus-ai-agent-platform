"use client";

import Link from "next/link";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/form";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { EmptyState, ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { useSubmit } from "@/hooks/use-submit";
import { formatRelative, humanize } from "@/lib/format";

import { supportApi } from "../services/support-api";
import { URGENCIES, type Issue, type IssueStatus, type Urgency } from "../types";
import { UrgencyBadge } from "./urgency-badge";

const PAGE_SIZE = 20;

export function IssuesView() {
  const { workspaceId } = useWorkspace();
  const [status, setStatus] = useState<IssueStatus | "">("open");
  const [urgency, setUrgency] = useState<Urgency | "">("");
  const [offset, setOffset] = useState(0);
  const issues = useResource(`issues:${workspaceId}:${status}:${urgency}:${offset}`, () =>
    supportApi.issues(workspaceId, {
      status: status || undefined,
      urgency: urgency || undefined,
      limit: PAGE_SIZE,
      offset,
    }),
  );
  const action = useSubmit();

  function changeStatus(issue: Issue, next: IssueStatus) {
    void action.run(async () => {
      await supportApi.setIssueStatus(workspaceId, issue.id, next);
      await issues.reload();
    });
  }

  return (
    <>
      <PageHeader title="Issues" description="Customer issues your agents logged, newest first." />
      <div className="mb-4 flex flex-col gap-3 sm:flex-row">
        <Select
          aria-label="Filter by status"
          className="sm:w-44"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as IssueStatus | "");
            setOffset(0);
          }}
        >
          <option value="open">Open</option>
          <option value="resolved">Resolved</option>
          <option value="">All</option>
        </Select>
        <Select
          aria-label="Filter by urgency"
          className="sm:w-44"
          value={urgency}
          onChange={(event) => {
            setUrgency(event.target.value as Urgency | "");
            setOffset(0);
          }}
        >
          <option value="">Any urgency</option>
          {URGENCIES.map((value) => (
            <option key={value} value={value}>
              {humanize(value)}
            </option>
          ))}
        </Select>
      </div>
      {action.error && (
        <Notice tone="danger" className="mb-4">
          {action.error}
        </Notice>
      )}
      <Card>
        {issues.loading ? (
          <LoadingState label="Loading issues…" />
        ) : issues.error || !issues.data ? (
          <ErrorState message={issues.error ?? "Could not load issues."} onRetry={issues.reload} />
        ) : issues.data.items.length === 0 ? (
          <EmptyState
            title="No issues found"
            description="Issues appear here when an agent logs them during a task."
          />
        ) : (
          <>
            <ul className="divide-y divide-line">
              {issues.data.items.map((issue) => (
                <li key={issue.id} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <UrgencyBadge urgency={issue.urgency} />
                      <Badge>{humanize(issue.category)}</Badge>
                      {issue.status === "resolved" && <Badge tone="success">Resolved</Badge>}
                    </div>
                    <p className="mt-2 text-sm font-medium text-ink">{issue.title}</p>
                    <p className="mt-1 line-clamp-2 text-sm text-ink-muted">{issue.summary}</p>
                    <p className="mt-1 text-xs text-ink-subtle">
                      {issue.customer_name ?? "Unknown customer"} · logged {formatRelative(issue.created_at)}
                      {issue.task_id && (
                        <>
                          {" · "}
                          <Link href={`/tasks/${issue.task_id}`} className="text-accent hover:underline">
                            View task
                          </Link>
                        </>
                      )}
                    </p>
                  </div>
                  <div className="shrink-0">
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={action.pending}
                      onClick={() => changeStatus(issue, issue.status === "open" ? "resolved" : "open")}
                    >
                      {issue.status === "open" ? "Resolve" : "Reopen"}
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
            <Pagination total={issues.data.total} limit={PAGE_SIZE} offset={offset} onChange={setOffset} />
          </>
        )}
      </Card>
    </>
  );
}
