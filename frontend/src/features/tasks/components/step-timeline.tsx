import { Icon } from "@/components/layout/icons";
import { JsonBlock } from "@/components/ui/json-block";
import { DecisionForm } from "@/features/approvals/components/decision-form";
import type { Tool } from "@/features/agents/types";
import { formatDateTime, formatDuration } from "@/lib/format";

import type { Step } from "../types";
import { ApprovalStatusBadge, StepStatusBadge } from "./status-badges";

interface StepTimelineProps {
  steps: Step[];
  tools: Map<string, Tool>;
  onDecided: () => void;
}

export function StepTimeline({ steps, tools, onDecided }: StepTimelineProps) {
  return (
    <ol className="space-y-4" aria-label="Execution steps">
      {steps.map((step) => (
        <li key={step.id} className="relative flex gap-3">
          <span
            className="flex size-8 shrink-0 items-center justify-center rounded-full border border-line bg-surface text-ink-muted"
            aria-hidden="true"
          >
            <Icon name={step.kind === "tool_call" ? "tool" : "message"} width={16} height={16} />
          </span>
          <div className="min-w-0 flex-1 rounded-lg border border-line bg-surface p-4">
            {step.kind === "assistant_message" ? (
              <MessageStep step={step} />
            ) : (
              <ToolCallStep step={step} tool={tools.get(step.tool_name ?? "")} onDecided={onDecided} />
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}

function MessageStep({ step }: { step: Step }) {
  return (
    <>
      <p className="text-xs font-medium text-ink-subtle">
        Step {step.position} · Agent · {formatDateTime(step.created_at)}
      </p>
      <p className="mt-1 whitespace-pre-wrap text-sm text-ink">
        {step.content?.trim() || <span className="text-ink-subtle">No message; the agent called tools.</span>}
      </p>
    </>
  );
}

function ToolCallStep({
  step,
  tool,
  onDecided,
}: {
  step: Step;
  tool: Tool | undefined;
  onDecided: () => void;
}) {
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-medium text-ink-subtle">
          Step {step.position} · Tool call
          {step.duration_ms !== null && ` · ${formatDuration(step.duration_ms)}`}
        </p>
        <StepStatusBadge status={step.status} />
      </div>
      <p className="mt-1 text-sm font-medium text-ink">
        {tool?.title ?? step.tool_name}{" "}
        <span className="font-mono text-xs font-normal text-ink-subtle">{step.tool_name}</span>
      </p>
      <div className="mt-3 grid gap-3 md:grid-cols-2">
        {step.arguments && <JsonBlock label="Arguments" value={step.arguments} />}
        {step.output && <JsonBlock label="Result" value={step.output} />}
      </div>
      {step.error && (
        <p className="mt-3 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger">{step.error}</p>
      )}
      {step.approval && (
        <div className="mt-3 rounded-md border border-line bg-canvas p-3">
          <div className="mb-2 flex flex-wrap items-center gap-2 text-sm font-medium text-ink">
            Approval <ApprovalStatusBadge status={step.approval.status} />
          </div>
          {step.approval.status === "pending" ? (
            <DecisionForm approvalId={step.approval.id} onDecided={onDecided} />
          ) : (
            <p className="text-sm text-ink-muted">
              {step.approval.decided_by
                ? `${step.approval.decided_by.full_name}, ${formatDateTime(step.approval.decided_at ?? step.created_at)}`
                : "Cancelled with the task"}
              {step.approval.comment && <>: “{step.approval.comment}”</>}
            </p>
          )}
        </div>
      )}
    </>
  );
}
