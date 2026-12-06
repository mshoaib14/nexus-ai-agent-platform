"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { Notice } from "@/components/ui/states";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";

import { AgentForm } from "./agent-form";

export function NewAgentView() {
  const router = useRouter();
  const { canManage } = useWorkspace();

  return (
    <>
      <PageHeader
        title="New agent"
        eyebrow={
          <Link href="/agents" className="hover:text-ink">
            Agents
          </Link>
        }
      />
      <Card className="max-w-3xl p-5 sm:p-6">
        {canManage ? (
          <AgentForm submitLabel="Create agent" onSaved={(agent) => router.push(`/agents/${agent.id}`)} />
        ) : (
          <Notice tone="warning">Only workspace owners and admins can create agents.</Notice>
        )}
      </Card>
    </>
  );
}
