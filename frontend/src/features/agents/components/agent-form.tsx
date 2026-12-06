"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Field, Input, Textarea } from "@/components/ui/form";
import { ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useResource } from "@/hooks/use-resource";
import { useSubmit } from "@/hooks/use-submit";

import { agentSchema, type AgentValues } from "../schemas";
import { agentsApi } from "../services/agents-api";
import type { Agent } from "../types";
import { ToolPicker } from "./tool-picker";

export const SUPPORT_TRIAGE_TEMPLATE = `You triage customer support messages for our team.
For each complaint: check whether the same customer already has an open issue, otherwise log a new issue with the right category and urgency.
Create a follow-up for high and critical issues, and alert the team channel about critical ones.
Finish with a short summary of what you did for each complaint.`;

interface AgentFormProps {
  agent?: Agent;
  submitLabel: string;
  onSaved: (agent: Agent) => void;
}

export function AgentForm({ agent, submitLabel, onSaved }: AgentFormProps) {
  const { workspaceId } = useWorkspace();
  const tools = useResource(`tools:${workspaceId}`, () => agentsApi.tools(workspaceId));
  const [instructions, setInstructions] = useState(agent?.instructions ?? "");
  const [selectedTools, setSelectedTools] = useState<string[]>(agent?.allowed_tools ?? []);
  const { submit, pending, error, fieldErrors } = useSubmit();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = {
      name: String(form.get("name") ?? ""),
      description: String(form.get("description") ?? ""),
      instructions,
      allowed_tools: selectedTools,
    };
    await submit(agentSchema, values, async (data: AgentValues) => {
      const saved = agent
        ? await agentsApi.update(workspaceId, agent.id, data)
        : await agentsApi.create(workspaceId, data);
      onSaved(saved);
    });
  }

  if (tools.loading) return <LoadingState label="Loading tools…" />;
  if (tools.error || !tools.data) {
    return <ErrorState message={tools.error ?? "Could not load tools."} onRetry={tools.reload} />;
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      {error && <Notice tone="danger">{error}</Notice>}
      <Field label="Name" error={fieldErrors.name}>
        {(props) => <Input {...props} name="name" defaultValue={agent?.name} required maxLength={80} />}
      </Field>
      <Field label="Description (optional)" error={fieldErrors.description} hint="Shown to your team.">
        {(props) => (
          <Input {...props} name="description" defaultValue={agent?.description ?? ""} maxLength={500} />
        )}
      </Field>
      <div className="space-y-1.5">
        <Field
          label="Instructions"
          error={fieldErrors.instructions}
          hint="What the agent should do with each task, in plain language."
        >
          {(props) => (
            <Textarea
              {...props}
              name="instructions"
              rows={8}
              value={instructions}
              onChange={(event) => setInstructions(event.target.value)}
              maxLength={8000}
            />
          )}
        </Field>
        {!instructions.trim() && (
          <Button variant="ghost" size="sm" onClick={() => setInstructions(SUPPORT_TRIAGE_TEMPLATE)}>
            Start from the support triage template
          </Button>
        )}
      </div>
      <ToolPicker
        tools={tools.data}
        selected={selectedTools}
        onChange={setSelectedTools}
        error={fieldErrors.allowed_tools}
      />
      <Button type="submit" loading={pending}>
        {submitLabel}
      </Button>
    </form>
  );
}
