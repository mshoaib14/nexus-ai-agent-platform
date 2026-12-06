"use client";

import Link from "next/link";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button, ButtonLink } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState, ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { TaskList } from "@/features/tasks/components/task-list";
import { tasksApi } from "@/features/tasks/services/tasks-api";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { formatDate } from "@/lib/format";

import { agentsApi } from "../services/agents-api";
import type { Agent } from "../types";
import { AgentForm } from "./agent-form";

export function AgentDetailView({ agentId }: { agentId: string }) {
  const { workspaceId } = useWorkspace();
  const agent = useResource(`agent:${workspaceId}:${agentId}`, () => agentsApi.get(workspaceId, agentId));

  if (agent.loading) return <LoadingState label="Loading agent…" />;
  if (agent.error || !agent.data) {
    return <ErrorState message={agent.error ?? "Could not load the agent."} onRetry={agent.reload} />;
  }
  return <AgentDetail agent={agent.data} onChange={agent.setData} />;
}

function AgentDetail({ agent, onChange }: { agent: Agent; onChange: (agent: Agent) => void }) {
  const { workspaceId, canManage } = useWorkspace();
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState(false);
  const [confirmingArchive, setConfirmingArchive] = useState(false);
  const tools = useResource(`tools:${workspaceId}`, () => agentsApi.tools(workspaceId));
  const tasks = useResource(`agent-tasks:${workspaceId}:${agent.id}`, () =>
    tasksApi.list(workspaceId, { agentId: agent.id, limit: 5 }),
  );

  async function setActive(isActive: boolean) {
    onChange(await agentsApi.update(workspaceId, agent.id, { is_active: isActive }));
  }

  const toolTitles = new Map(tools.data?.map((tool) => [tool.name, tool]) ?? []);

  return (
    <>
      <PageHeader
        title={agent.name}
        description={agent.description || undefined}
        eyebrow={
          <Link href="/agents" className="hover:text-ink">
            Agents
          </Link>
        }
        actions={
          <>
            {agent.is_active && <ButtonLink href={`/tasks/new?agent=${agent.id}`}>Run a task</ButtonLink>}
            {canManage && !editing && (
              <Button variant="secondary" onClick={() => setEditing(true)}>
                Edit
              </Button>
            )}
            {canManage &&
              (agent.is_active ? (
                <Button variant="secondary" onClick={() => setConfirmingArchive(true)}>
                  Archive
                </Button>
              ) : (
                <Button variant="secondary" onClick={() => void setActive(true)}>
                  Restore
                </Button>
              ))}
          </>
        }
      />

      {!agent.is_active && (
        <Notice tone="warning" className="mb-6">
          This agent is archived. It keeps its task history but cannot take new tasks.
        </Notice>
      )}
      {saved && !editing && (
        <Notice tone="success" className="mb-6">
          Changes saved. They apply to new runs.
        </Notice>
      )}

      {editing ? (
        <Card className="max-w-3xl p-5 sm:p-6">
          <AgentForm
            agent={agent}
            submitLabel="Save changes"
            onSaved={(updated) => {
              onChange(updated);
              setEditing(false);
              setSaved(true);
            }}
          />
          <Button variant="ghost" className="mt-3" onClick={() => setEditing(false)}>
            Cancel
          </Button>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            <Card>
              <CardHeader title="Instructions" description={`Created ${formatDate(agent.created_at)}`} />
              <p className="whitespace-pre-wrap p-5 text-sm leading-6 text-ink">{agent.instructions}</p>
            </Card>
            <Card>
              <CardHeader title="Recent tasks" />
              {tasks.loading ? (
                <LoadingState />
              ) : tasks.error || !tasks.data ? (
                <ErrorState message={tasks.error ?? "Could not load tasks."} onRetry={tasks.reload} />
              ) : tasks.data.items.length === 0 ? (
                <EmptyState title="No tasks yet" description="Tasks this agent runs will appear here." />
              ) : (
                <TaskList tasks={tasks.data.items} />
              )}
            </Card>
          </div>
          <Card className="h-fit">
            <CardHeader title="Allowed tools" />
            {agent.allowed_tools.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">No tools. The agent can only reply with a summary.</p>
            ) : (
              <ul className="divide-y divide-line">
                {agent.allowed_tools.map((name) => (
                  <li key={name} className="px-5 py-3">
                    <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-ink">
                      {toolTitles.get(name)?.title ?? name}
                      {toolTitles.get(name)?.requires_approval && (
                        <Badge tone="warning">Needs approval</Badge>
                      )}
                    </p>
                    <p className="mt-0.5 font-mono text-xs text-ink-subtle">{name}</p>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}

      <ConfirmDialog
        open={confirmingArchive}
        title="Archive this agent?"
        description="It will stop taking new tasks. Its task history stays available, and you can restore it later."
        confirmLabel="Archive agent"
        onConfirm={() => setActive(false)}
        onClose={() => setConfirmingArchive(false)}
      />
    </>
  );
}
