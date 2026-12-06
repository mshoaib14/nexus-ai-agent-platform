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
import { formatDay } from "@/lib/format";

import { supportApi } from "../services/support-api";
import type { FollowUp, FollowUpStatus } from "../types";
import { UrgencyBadge } from "./urgency-badge";

const PAGE_SIZE = 20;

export function FollowUpsView() {
  const { workspaceId } = useWorkspace();
  const [status, setStatus] = useState<FollowUpStatus | "">("open");
  const [offset, setOffset] = useState(0);
  const followUps = useResource(`follow-ups:${workspaceId}:${status}:${offset}`, () =>
    supportApi.followUps(workspaceId, { status: status || undefined, limit: PAGE_SIZE, offset }),
  );
  const action = useSubmit();

  function changeStatus(followUp: FollowUp, next: FollowUpStatus) {
    void action.run(async () => {
      await supportApi.setFollowUpStatus(workspaceId, followUp.id, next);
      await followUps.reload();
    });
  }

  return (
    <>
      <PageHeader title="Follow-ups" description="Actions agents planned for your team, soonest due first." />
      <div className="mb-4 w-full sm:w-44">
        <Select
          aria-label="Filter by status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as FollowUpStatus | "");
            setOffset(0);
          }}
        >
          <option value="open">Open</option>
          <option value="done">Done</option>
          <option value="">All</option>
        </Select>
      </div>
      {action.error && (
        <Notice tone="danger" className="mb-4">
          {action.error}
        </Notice>
      )}
      <Card>
        {followUps.loading ? (
          <LoadingState label="Loading follow-ups…" />
        ) : followUps.error || !followUps.data ? (
          <ErrorState message={followUps.error ?? "Could not load follow-ups."} onRetry={followUps.reload} />
        ) : followUps.data.items.length === 0 ? (
          <EmptyState
            title="No follow-ups found"
            description="Agents create follow-ups for high and critical issues."
          />
        ) : (
          <>
            <ul className="divide-y divide-line">
              {followUps.data.items.map((followUp) => {
                return (
                  <li
                    key={followUp.id}
                    className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:justify-between"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <UrgencyBadge urgency={followUp.priority} />
                        {followUp.is_overdue && <Badge tone="danger">Overdue</Badge>}
                        {followUp.status === "done" && <Badge tone="success">Done</Badge>}
                      </div>
                      <p className="mt-2 text-sm font-medium text-ink">{followUp.title}</p>
                      {followUp.details && <p className="mt-1 text-sm text-ink-muted">{followUp.details}</p>}
                      <p className="mt-1 text-xs text-ink-subtle">
                        {followUp.due_date ? `Due ${formatDay(followUp.due_date)}` : "No due date"}
                        {followUp.issue && ` · Issue: ${followUp.issue.title}`}
                        {followUp.task_id && (
                          <>
                            {" · "}
                            <Link href={`/tasks/${followUp.task_id}`} className="text-accent hover:underline">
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
                        onClick={() => changeStatus(followUp, followUp.status === "open" ? "done" : "open")}
                      >
                        {followUp.status === "open" ? "Mark done" : "Reopen"}
                      </Button>
                    </div>
                  </li>
                );
              })}
            </ul>
            <Pagination total={followUps.data.total} limit={PAGE_SIZE} offset={offset} onChange={setOffset} />
          </>
        )}
      </Card>
    </>
  );
}
