"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/form";
import { Notice } from "@/components/ui/states";
import { useSubmit } from "@/hooks/use-submit";

import { MIN_PASSWORD_LENGTH, loginSchema, signupSchema } from "../schemas";
import { authApi } from "../services/auth-api";

/** Only allow redirects to paths on this site. */
export function safeRedirectTarget(value: string | null): string {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.startsWith("/\\")) {
    return "/dashboard";
  }
  return value;
}

function useAfterSignIn() {
  const router = useRouter();
  return () => {
    const next = new URLSearchParams(window.location.search).get("next");
    router.replace(safeRedirectTarget(next));
    router.refresh();
  };
}

function formValues(event: FormEvent<HTMLFormElement>): Record<string, string> {
  event.preventDefault();
  return Object.fromEntries(
    [...new FormData(event.currentTarget).entries()].map(([key, value]) => [key, String(value)]),
  );
}

export function LoginForm() {
  const { submit, pending, error, fieldErrors } = useSubmit();
  const afterSignIn = useAfterSignIn();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    if (await submit(loginSchema, formValues(event), authApi.login)) afterSignIn();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <div>
        <h1 className="text-xl font-semibold text-ink">Sign in</h1>
        <p className="mt-1 text-sm text-ink-muted">Welcome back to Nexus.</p>
      </div>
      {error && <Notice tone="danger">{error}</Notice>}
      <Field label="E-mail" error={fieldErrors.email}>
        {(props) => <Input {...props} name="email" type="email" autoComplete="email" required />}
      </Field>
      <Field label="Password" error={fieldErrors.password}>
        {(props) => (
          <Input {...props} name="password" type="password" autoComplete="current-password" required />
        )}
      </Field>
      <Button type="submit" className="w-full" loading={pending}>
        Sign in
      </Button>
      <p className="text-center text-sm text-ink-muted">
        New to Nexus?{" "}
        <Link href="/signup" className="font-medium text-accent hover:underline">
          Create an account
        </Link>
      </p>
    </form>
  );
}

export function SignupForm() {
  const { submit, pending, error, fieldErrors } = useSubmit();
  const afterSignIn = useAfterSignIn();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    if (await submit(signupSchema, formValues(event), authApi.register)) afterSignIn();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <div>
        <h1 className="text-xl font-semibold text-ink">Create your account</h1>
        <p className="mt-1 text-sm text-ink-muted">You will be the owner of a new workspace.</p>
      </div>
      {error && <Notice tone="danger">{error}</Notice>}
      <Field label="Full name" error={fieldErrors.full_name}>
        {(props) => <Input {...props} name="full_name" autoComplete="name" required maxLength={120} />}
      </Field>
      <Field label="E-mail" error={fieldErrors.email}>
        {(props) => <Input {...props} name="email" type="email" autoComplete="email" required />}
      </Field>
      <Field
        label="Password"
        error={fieldErrors.password}
        hint={`At least ${MIN_PASSWORD_LENGTH} characters.`}
      >
        {(props) => (
          <Input
            {...props}
            name="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={MIN_PASSWORD_LENGTH}
          />
        )}
      </Field>
      <Field label="Workspace name" error={fieldErrors.workspace_name} hint="Usually your team or company.">
        {(props) => (
          <Input {...props} name="workspace_name" autoComplete="organization" required maxLength={120} />
        )}
      </Field>
      <Button type="submit" className="w-full" loading={pending}>
        Create account
      </Button>
      <p className="text-center text-sm text-ink-muted">
        Already have an account?{" "}
        <Link href="/login" className="font-medium text-accent hover:underline">
          Sign in
        </Link>
      </p>
    </form>
  );
}
