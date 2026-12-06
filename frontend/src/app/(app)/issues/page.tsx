import type { Metadata } from "next";

import { IssuesView } from "@/features/support/components/issues-view";

export const metadata: Metadata = { title: "Issues" };

export default function IssuesPage() {
  return <IssuesView />;
}
