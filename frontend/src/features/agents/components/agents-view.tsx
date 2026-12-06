"use client";

import Link from "next/link";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { formatRelative, pluralize } from "@/lib/format";

import { agentsApi } from "../services/agents-api";

const PAGE_SIZE = 20;

export function AgentsView() {
  const { workspaceId, canManage } = useWorkspace();
  const [offset, setOffset] = useState(0);
  const [includeArchived, setIncludeArchived] = useState(false);
  const agents = useResource(`agents:${workspaceId}:${includeArchived}:${offset}`, () =>
    agentsApi.list(workspaceId, { includeArchived, limit: PAGE_SIZE, offset }),
  );

  return (
    <>
      <PageHeader
        title="Agents"
        description="Each agent follows its instructions and may only use the tools it was given."
        actions={canManage && <ButtonLink href="/agents/new">New agent</ButtonLink>}
      />
      <label className="mb-4 inline-flex items-center gap-2 text-sm text-ink-muted">
        <input
          type="checkbox"
          className="size-4 accent-accent"
          checked={includeArchived}
          onChange={(event) => {
            setIncludeArchived(event.target.checked);
            setOffset(0);
          }}
        />
        Show archived agents
      </label>
      <Card>
        {agents.loading ? (
          <LoadingState label="Loading agents…" />
        ) : agents.error || !agents.data ? (
          <ErrorState message={agents.error ?? "Could not load agents."} onRetry={agents.reload} />
        ) : agents.data.items.length === 0 ? (
          <EmptyState
            title="No agents yet"
            description={
              canManage
                ? "Create an agent to triage customer complaints and plan follow-ups."
                : "A workspace owner or admin can create agents."
            }
            action={canManage && <ButtonLink href="/agents/new">Create an agent</ButtonLink>}
          />
        ) : (
          <>
            <ul className="divide-y divide-line">
              {agents.data.items.map((agent) => (
                <li key={agent.id}>
                  <Link
                    href={`/agents/${agent.id}`}
                    className="flex flex-col gap-2 px-5 py-4 transition-colors hover:bg-canvas sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0">
                      <p className="flex items-center gap-2 text-sm font-medium text-ink">
                        <span className="truncate">{agent.name}</span>
                        {!agent.is_active && <Badge>Archived</Badge>}
                      </p>
                      <p className="mt-0.5 truncate text-sm text-ink-muted">
                        {agent.description || "No description"}
                      </p>
                    </div>
                    <p className="shrink-0 text-xs text-ink-subtle">
                      {pluralize(agent.allowed_tools.length, "tool")} · updated{" "}
                      {formatRelative(agent.updated_at)}
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
            <Pagination total={agents.data.total} limit={PAGE_SIZE} offset={offset} onChange={setOffset} />
          </>
        )}
      </Card>
    </>
  );
}
