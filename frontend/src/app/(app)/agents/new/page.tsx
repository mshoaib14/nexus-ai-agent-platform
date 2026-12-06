import type { Metadata } from "next";

import { NewAgentView } from "@/features/agents/components/new-agent-view";

export const metadata: Metadata = { title: "New agent" };

export default function NewAgentPage() {
  return <NewAgentView />;
}
