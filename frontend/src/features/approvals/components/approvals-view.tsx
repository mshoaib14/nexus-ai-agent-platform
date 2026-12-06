"use client";

import Link from "next/link";
import { useState } from "react";

import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/form";
import { JsonBlock } from "@/components/ui/json-block";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { agentsApi } from "@/features/agents/services/agents-api";
import { ApprovalStatusBadge } from "@/features/tasks/components/status-badges";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { formatDateTime, formatRelative, humanize } from "@/lib/format";

import { approvalsApi } from "../services/approvals-api";
import type { Approval, ApprovalStatus } from "../types";
import { DecisionForm } from "./decision-form";

const PAGE_SIZE = 10;
const STATUSES: readonly ApprovalStatus[] = ["pending", "approved", "rejected", "cancelled"];

export function ApprovalsView() {
  const { workspaceId, canManage } = useWorkspace();
  const [status, setStatus] = useState<ApprovalStatus | "">("pending");
  const [offset, setOffset] = useState(0);
  const approvals = useResource(`approvals:${workspaceId}:${status}:${offset}`, () =>
    approvalsApi.list(workspaceId, { status: status || undefined, limit: PAGE_SIZE, offset }),
  );
  const tools = useResource(`tools:${workspaceId}`, () => agentsApi.tools(workspaceId));
  const toolTitles = new Map(tools.data?.map((tool) => [tool.name, tool.title]) ?? []);

  return (
    <>
      <PageHeader
        title="Approvals"
        description={
          canManage
            ? "Protected actions agents want to take. Nothing happens until you decide."
            : "Protected actions agents want to take. Owners and admins decide on them."
        }
      />
      <div className="mb-4 w-full sm:w-56">
        <Select
          aria-label="Filter by status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as ApprovalStatus | "");
            setOffset(0);
          }}
        >
          <option value="">All</option>
          {STATUSES.map((value) => (
            <option key={value} value={value}>
              {humanize(value)}
            </option>
          ))}
        </Select>
      </div>
      {approvals.loading ? (
        <LoadingState label="Loading approvals…" />
      ) : approvals.error || !approvals.data ? (
        <Card>
          <ErrorState message={approvals.error ?? "Could not load approvals."} onRetry={approvals.reload} />
        </Card>
      ) : approvals.data.items.length === 0 ? (
        <Card>
          <EmptyState
            title={status === "pending" ? "Nothing waiting for approval" : "No approvals here"}
            description="When an agent wants to alert the team, the request appears here."
          />
        </Card>
      ) : (
        <div className="space-y-4">
          {approvals.data.items.map((approval) => (
            <ApprovalCard
              key={approval.id}
              approval={approval}
              toolTitle={toolTitles.get(approval.step.tool_name ?? "")}
              onDecided={() => void approvals.reload()}
            />
          ))}
          {approvals.data.total > PAGE_SIZE && (
            <Card>
              <Pagination
                total={approvals.data.total}
                limit={PAGE_SIZE}
                offset={offset}
                onChange={setOffset}
              />
            </Card>
          )}
        </div>
      )}
    </>
  );
}

interface ApprovalCardProps {
  approval: Approval;
  toolTitle: string | undefined;
  onDecided: () => void;
}

function ApprovalCard({ approval, toolTitle, onDecided }: ApprovalCardProps) {
  return (
    <Card className="p-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink">
            {toolTitle ?? approval.step.tool_name ?? "Tool call"}
          </p>
          <p className="mt-0.5 text-xs text-ink-subtle">
            Task{" "}
            <Link href={`/tasks/${approval.task.id}`} className="font-medium text-accent hover:underline">
              {approval.task.title}
            </Link>{" "}
            · {approval.task.agent.name} · requested {formatRelative(approval.created_at)}
          </p>
        </div>
        <div className="shrink-0 self-start">
          <ApprovalStatusBadge status={approval.status} />
        </div>
      </div>
      {approval.step.arguments && (
        <JsonBlock label="What the agent wants to do" value={approval.step.arguments} className="mt-4" />
      )}
      <div className="mt-4">
        {approval.status === "pending" ? (
          <DecisionForm approvalId={approval.id} onDecided={onDecided} />
        ) : (
          <p className="text-sm text-ink-muted">
            {approval.decided_by
              ? `Decided by ${approval.decided_by.full_name}, ${formatDateTime(approval.decided_at ?? approval.created_at)}`
              : "Cancelled with its task"}
            {approval.comment && <>: “{approval.comment}”</>}
          </p>
        )}
      </div>
    </Card>
  );
}
