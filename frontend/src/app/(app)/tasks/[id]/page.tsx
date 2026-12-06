"use client";

import { useParams } from "next/navigation";

import { TaskDetailView } from "@/features/tasks/components/task-detail-view";

export default function TaskPage() {
  const { id } = useParams<{ id: string }>();
  return <TaskDetailView taskId={id} />;
}
