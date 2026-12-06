"use client";

import { useCallback, useState } from "react";
import type { z } from "zod";

import { ApiError } from "@/lib/api/client";
import { validate, type FieldErrors } from "@/lib/validation";

export interface SubmitState {
  pending: boolean;
  error: string | null;
  fieldErrors: FieldErrors;
  /** Validates `values`, then runs `action` with the parsed data. Resolves true on success. */
  submit: <Schema extends z.ZodType>(
    schema: Schema,
    values: unknown,
    action: (data: z.output<Schema>) => Promise<unknown>,
  ) => Promise<boolean>;
  /** Runs an action that needs no form validation. */
  run: (action: () => Promise<unknown>) => Promise<boolean>;
  reset: () => void;
}

export function useSubmit(): SubmitState {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});

  const run = useCallback(async (action: () => Promise<unknown>) => {
    setPending(true);
    setError(null);
    setFieldErrors({});
    try {
      await action();
      return true;
    } catch (caught) {
      if (caught instanceof ApiError && Object.keys(caught.fieldErrors).length) {
        setFieldErrors(caught.fieldErrors);
      } else {
        setError(caught instanceof Error ? caught.message : "Something went wrong. Please try again.");
      }
      return false;
    } finally {
      setPending(false);
    }
  }, []);

  const submit = useCallback(
    async <Schema extends z.ZodType>(
      schema: Schema,
      values: unknown,
      action: (data: z.output<Schema>) => Promise<unknown>,
    ) => {
      const result = validate(schema, values);
      if (!result.ok) {
        setError(null);
        setFieldErrors(result.errors);
        return false;
      }
      return run(() => action(result.data));
    },
    [run],
  );

  const reset = useCallback(() => {
    setError(null);
    setFieldErrors({});
  }, []);

  return { pending, error, fieldErrors, submit, run, reset };
}
