"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Field, Textarea } from "@/components/ui/form";
import { Notice } from "@/components/ui/states";
import { useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { useSubmit } from "@/hooks/use-submit";

import { decisionSchema } from "../schemas";
import { approvalsApi } from "../services/approvals-api";
import type { Decision } from "../types";

interface DecisionFormProps {
  approvalId: string;
  onDecided: () => void;
}

/** Approve or reject a protected action. Only owners and admins can decide. */
export function DecisionForm({ approvalId, onDecided }: DecisionFormProps) {
  const { workspaceId, canManage } = useWorkspace();
  const [comment, setComment] = useState("");
  const [choice, setChoice] = useState<Decision | null>(null);
  const { submit, pending, error, fieldErrors } = useSubmit();

  if (!canManage) {
    return (
      <p className="text-sm text-ink-muted">
        Waiting for a workspace owner or admin to approve or reject this.
      </p>
    );
  }

  async function decide(decision: Decision) {
    setChoice(decision);
    const ok = await submit(decisionSchema, { comment }, (data) =>
      approvalsApi.decide(workspaceId, approvalId, decision, data.comment),
    );
    if (ok) onDecided();
  }

  return (
    <div className="space-y-3">
      {error && <Notice tone="danger">{error}</Notice>}
      <Field label="Comment (optional)" error={fieldErrors.comment} hint="The agent sees this if you reject.">
        {(props) => (
          <Textarea
            {...props}
            rows={2}
            maxLength={1000}
            value={comment}
            onChange={(event) => setComment(event.target.value)}
          />
        )}
      </Field>
      <div className="flex flex-wrap gap-2">
        <Button
          onClick={() => void decide("approve")}
          loading={pending && choice === "approve"}
          disabled={pending}
        >
          Approve
        </Button>
        <Button
          variant="secondary"
          onClick={() => void decide("reject")}
          loading={pending && choice === "reject"}
          disabled={pending}
        >
          Reject
        </Button>
      </div>
    </div>
  );
}
