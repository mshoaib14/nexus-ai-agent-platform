"use client";

import { useState, type FormEvent } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Field, Input, Select } from "@/components/ui/form";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState, LoadingState, Notice } from "@/components/ui/states";
import { useResource } from "@/hooks/use-resource";
import { useSubmit } from "@/hooks/use-submit";
import { humanize } from "@/lib/format";

import { memberSchema, webhookSchema, workspaceNameSchema } from "../schemas";
import { workspacesApi } from "../services/workspaces-api";
import type { Member, Workspace } from "../types";
import { useWorkspace } from "./workspace-provider";

export function SettingsView() {
  const { workspaceId } = useWorkspace();
  const workspace = useResource(`workspace:${workspaceId}`, () => workspacesApi.get(workspaceId));

  return (
    <>
      <PageHeader title="Settings" description="Workspace, team channel and members" />
      {workspace.loading ? (
        <LoadingState label="Loading settings…" />
      ) : workspace.error || !workspace.data ? (
        <ErrorState message={workspace.error ?? "Could not load the workspace."} onRetry={workspace.reload} />
      ) : (
        <div className="space-y-6">
          <WorkspaceSection workspace={workspace.data} onSaved={workspace.setData} />
          <TeamChannelSection workspace={workspace.data} onSaved={workspace.setData} />
          <MembersSection />
          <NewWorkspaceSection />
          <AiProviderSection />
        </div>
      )}
    </>
  );
}

interface WorkspaceSectionProps {
  workspace: Workspace;
  onSaved: (workspace: Workspace) => void;
}

function WorkspaceSection({ workspace, onSaved }: WorkspaceSectionProps) {
  const { canManage, refreshProfile } = useWorkspace();
  const { submit, pending, error, fieldErrors } = useSubmit();
  const [saved, setSaved] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(false);
    const name = String(new FormData(event.currentTarget).get("name") ?? "");
    const ok = await submit(workspaceNameSchema, { name }, async (data) => {
      onSaved(await workspacesApi.update(workspace.id, data));
      await refreshProfile();
    });
    setSaved(ok);
  }

  return (
    <Card>
      <CardHeader
        title="Workspace"
        description={
          <>
            Your role: <Badge tone="accent">{humanize(workspace.role)}</Badge>
          </>
        }
      />
      <form onSubmit={handleSubmit} className="max-w-md space-y-4 p-5" noValidate>
        {error && <Notice tone="danger">{error}</Notice>}
        {saved && <Notice tone="success">Workspace renamed.</Notice>}
        <Field label="Name" error={fieldErrors.name}>
          {(props) => (
            <Input
              {...props}
              name="name"
              defaultValue={workspace.name}
              maxLength={120}
              disabled={!canManage}
            />
          )}
        </Field>
        {canManage && (
          <Button type="submit" loading={pending}>
            Save name
          </Button>
        )}
      </form>
    </Card>
  );
}

function TeamChannelSection({ workspace, onSaved }: WorkspaceSectionProps) {
  const { canManage } = useWorkspace();
  const { submit, pending, error, fieldErrors } = useSubmit();
  const [saved, setSaved] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(false);
    const url = String(new FormData(event.currentTarget).get("team_webhook_url") ?? "");
    const ok = await submit(webhookSchema, { team_webhook_url: url }, async (data) => {
      onSaved(await workspacesApi.update(workspace.id, data));
    });
    setSaved(ok);
  }

  return (
    <Card>
      <CardHeader
        title="Team channel"
        description="Approved “Alert the team” actions are posted here as Slack-compatible JSON ({ text })."
      />
      <form onSubmit={handleSubmit} className="max-w-xl space-y-4 p-5" noValidate>
        {error && <Notice tone="danger">{error}</Notice>}
        {saved && <Notice tone="success">Team channel saved.</Notice>}
        {!workspace.team_webhook_url && (
          <Notice tone="warning">No webhook is set. Approved team alerts will fail until you add one.</Notice>
        )}
        <Field
          label="Incoming webhook URL"
          error={fieldErrors.team_webhook_url}
          hint="For example a Slack incoming webhook. Leave empty to remove it."
        >
          {(props) => (
            <Input
              {...props}
              name="team_webhook_url"
              type="url"
              defaultValue={workspace.team_webhook_url ?? ""}
              placeholder="https://hooks.slack.com/services/…"
              disabled={!canManage}
            />
          )}
        </Field>
        {canManage ? (
          <Button type="submit" loading={pending}>
            Save webhook
          </Button>
        ) : (
          <p className="text-sm text-ink-subtle">Only owners and admins can change the team channel.</p>
        )}
      </form>
    </Card>
  );
}

function MembersSection() {
  const { workspaceId, canManage, profile } = useWorkspace();
  const members = useResource(`members:${workspaceId}`, () => workspacesApi.members(workspaceId));
  const invite = useSubmit();
  const [added, setAdded] = useState(false);
  const [removing, setRemoving] = useState<Member | null>(null);

  async function handleInvite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAdded(false);
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const ok = await invite.submit(
      memberSchema,
      { email: String(form.get("email") ?? ""), role: String(form.get("role") ?? "member") },
      async (data) => {
        await workspacesApi.addMember(workspaceId, data.email, data.role);
        await members.reload();
      },
    );
    if (ok) {
      formElement.reset();
      setAdded(true);
    }
  }

  return (
    <Card>
      <CardHeader title="Members" description="Owners and admins manage agents and decide on approvals." />
      <div className="grid gap-8 p-5 lg:grid-cols-2">
        <div>
          {members.loading ? (
            <LoadingState />
          ) : members.error || !members.data ? (
            <ErrorState message={members.error ?? "Could not load members."} onRetry={members.reload} />
          ) : (
            <ul className="divide-y divide-line rounded-md border border-line">
              {members.data.map((member) => (
                <li key={member.id} className="flex items-center justify-between gap-3 px-3 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-ink">
                      {member.user.full_name}
                      {member.user.id === profile.id && <span className="text-ink-subtle"> (you)</span>}
                    </p>
                    <p className="truncate text-xs text-ink-subtle">{member.user.email}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <Badge tone={member.role === "member" ? "neutral" : "accent"}>
                      {humanize(member.role)}
                    </Badge>
                    {canManage && member.role !== "owner" && member.user.id !== profile.id && (
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label={`Remove ${member.user.full_name}`}
                        onClick={() => setRemoving(member)}
                      >
                        Remove
                      </Button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
        {canManage ? (
          <form onSubmit={handleInvite} className="space-y-3" noValidate>
            <h3 className="text-sm font-semibold text-ink">Add a member</h3>
            <p className="text-sm text-ink-muted">They need a Nexus account with this e-mail address.</p>
            {invite.error && <Notice tone="danger">{invite.error}</Notice>}
            {added && <Notice tone="success">Member added.</Notice>}
            <Field label="E-mail" error={invite.fieldErrors.email}>
              {(props) => <Input {...props} name="email" type="email" />}
            </Field>
            <div className="flex gap-2">
              <Select name="role" aria-label="Role" defaultValue="member" className="w-36">
                <option value="member">Member</option>
                <option value="admin">Admin</option>
              </Select>
              <Button type="submit" variant="secondary" loading={invite.pending}>
                Add member
              </Button>
            </div>
          </form>
        ) : (
          <p className="text-sm text-ink-subtle">Only owners and admins can add or remove members.</p>
        )}
      </div>
      <ConfirmDialog
        open={removing !== null}
        title="Remove this member?"
        description={`${removing?.user.full_name ?? "They"} will lose access to this workspace.`}
        confirmLabel="Remove member"
        onConfirm={async () => {
          if (removing) await workspacesApi.removeMember(workspaceId, removing.id);
          await members.reload();
        }}
        onClose={() => setRemoving(null)}
      />
    </Card>
  );
}

function NewWorkspaceSection() {
  const { refreshProfile, setActiveWorkspace } = useWorkspace();
  const { submit, pending, error, fieldErrors } = useSubmit();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = String(new FormData(event.currentTarget).get("name") ?? "");
    await submit(workspaceNameSchema, { name }, async (data) => {
      const workspace = await workspacesApi.create(data.name);
      await refreshProfile();
      setActiveWorkspace(workspace.id);
    });
  }

  return (
    <Card>
      <CardHeader
        title="Create another workspace"
        description="Each workspace has its own agents, tasks, records and members."
      />
      <form onSubmit={handleSubmit} className="max-w-md space-y-4 p-5" noValidate>
        {error && <Notice tone="danger">{error}</Notice>}
        <Field label="Workspace name" error={fieldErrors.name}>
          {(props) => <Input {...props} name="name" maxLength={120} />}
        </Field>
        <Button type="submit" variant="secondary" loading={pending}>
          Create workspace
        </Button>
      </form>
    </Card>
  );
}

function AiProviderSection() {
  const { systemInfo } = useWorkspace();
  if (!systemInfo) return null;
  return (
    <Card>
      <CardHeader
        title="Agent runtime"
        description="Configured by the server administrator through environment variables."
      />
      <dl className="grid gap-4 p-5 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-ink-subtle">Provider</dt>
          <dd className="mt-0.5 font-medium text-ink">{systemInfo.ai_provider}</dd>
        </div>
        <div>
          <dt className="text-ink-subtle">Model</dt>
          <dd className="mt-0.5 font-mono text-xs text-ink">{systemInfo.ai_model}</dd>
        </div>
        <div>
          <dt className="text-ink-subtle">Step limit per run</dt>
          <dd className="mt-0.5 font-medium text-ink">{systemInfo.max_agent_steps}</dd>
        </div>
      </dl>
      {!systemInfo.uses_language_model && (
        <Notice tone="warning" className="mx-5 mb-5">
          Agents run the offline rule-based triage planner, not a language model. The tools still act on real
          records. Set AI_PROVIDER=openai and OPENAI_API_KEY on the server to use a language model.
        </Notice>
      )}
    </Card>
  );
}
