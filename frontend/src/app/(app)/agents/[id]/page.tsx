"use client";

import { useParams } from "next/navigation";

import { AgentDetailView } from "@/features/agents/components/agent-detail-view";

export default function AgentPage() {
  const { id } = useParams<{ id: string }>();
  return <AgentDetailView agentId={id} />;
}
