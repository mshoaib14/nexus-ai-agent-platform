"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";

import { Button, ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field, Input, Select, Textarea } from "@/components/ui/form";
import { PageHeader } from "@/components/ui/page-header";
import { EmptyState, ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { agentsApi } from "@/features/agents/services/agents-api";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { useSubmit } from "@/hooks/use-submit";
import { formatNumber } from "@/lib/format";

import { taskSchema } from "../schemas";
import { tasksApi } from "../services/tasks-api";

const DEFAULT_MAX_INPUT_CHARS = 20_000;
const AGENT_PAGE_LIMIT = 100;

export function NewTaskView() {
  const { workspaceId, canManage } = useWorkspace();
  const agents = useResource(`active-agents:${workspaceId}`, () =>
    agentsApi.list(workspaceId, { limit: AGENT_PAGE_LIMIT }),
  );

  return (
    <>
      <PageHeader
        title="New task"
        description="Give an agent customer complaints or support notes to work through."
        eyebrow={
          <Link href="/tasks" className="hover:text-ink">
            Tasks
          </Link>
        }
      />
      <Card className="max-w-3xl p-5 sm:p-6">
        {agents.loading ? (
          <LoadingState label="Loading agents…" />
        ) : agents.error || !agents.data ? (
          <ErrorState message={agents.error ?? "Could not load agents."} onRetry={agents.reload} />
        ) : agents.data.items.length === 0 ? (
          <EmptyState
            title="No active agents"
            description="A task needs an agent to run it."
            action={
              canManage ? (
                <ButtonLink href="/agents/new">Create an agent</ButtonLink>
              ) : (
                <p className="text-sm text-ink-subtle">Ask a workspace owner or admin to create one.</p>
              )
            }
          />
        ) : (
          <TaskForm agents={agents.data.items.map(({ id, name }) => ({ id, name }))} />
        )}
      </Card>
    </>
  );
}

function TaskForm({ agents }: { agents: { id: string; name: string }[] }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { workspaceId, systemInfo } = useWorkspace();
  const { submit, pending, error, fieldErrors } = useSubmit();
  const [input, setInput] = useState("");
  const maxChars = systemInfo?.max_task_input_chars ?? DEFAULT_MAX_INPUT_CHARS;
  const requestedAgent = searchParams.get("agent");
  const defaultAgent = agents.some((agent) => agent.id === requestedAgent) ? requestedAgent! : agents[0].id;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = { agent_id: String(form.get("agent_id")), title: String(form.get("title")), input };
    await submit(taskSchema(maxChars), values, async (data) => {
      const task = await tasksApi.submit(workspaceId, data);
      router.push(`/tasks/${task.id}`);
    });
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      {error && <Notice tone="danger">{error}</Notice>}
      {systemInfo && !systemInfo.uses_language_model && (
        <Notice tone="warning">
          This server runs agents with the offline rule-based planner. It splits the input into complaints by
          blank lines, reads “From:” lines as customer names and classifies each complaint with keyword rules.
        </Notice>
      )}
      <Field label="Agent" error={fieldErrors.agent_id}>
        {(props) => (
          <Select {...props} name="agent_id" defaultValue={defaultAgent}>
            {agents.map((agent) => (
              <option key={agent.id} value={agent.id}>
                {agent.name}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Field label="Title" error={fieldErrors.title} hint="For example: Monday morning inbox">
        {(props) => <Input {...props} name="title" required maxLength={200} />}
      </Field>
      <Field
        label="Input"
        error={fieldErrors.input}
        hint={`${formatNumber(input.length)} / ${formatNumber(maxChars)} characters. Separate complaints with a blank line.`}
      >
        {(props) => (
          <Textarea
            {...props}
            name="input"
            rows={12}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder={"From: Customer name\nWhat happened, in their words…"}
          />
        )}
      </Field>
      <Button type="submit" loading={pending}>
        Start task
      </Button>
    </form>
  );
}
