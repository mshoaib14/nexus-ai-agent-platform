import type { Metadata } from "next";
import { Suspense } from "react";

import { LoadingState } from "@/components/ui/states";
import { NewTaskView } from "@/features/tasks/components/new-task-view";

export const metadata: Metadata = { title: "New task" };

export default function NewTaskPage() {
  return (
    <Suspense fallback={<LoadingState />}>
      <NewTaskView />
    </Suspense>
  );
}
