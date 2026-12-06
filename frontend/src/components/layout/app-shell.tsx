"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/form";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { authApi } from "@/features/auth/services/auth-api";
import { WorkspaceProvider, useWorkspace } from "@/features/workspaces/components/workspace-provider";
import { cn } from "@/lib/cn";

import { Icon, type IconName } from "./icons";
import { Logo } from "./logo";

const NAVIGATION: { href: string; label: string; icon: IconName }[] = [
  { href: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/tasks", label: "Tasks", icon: "tasks" },
  { href: "/approvals", label: "Approvals", icon: "approval" },
  { href: "/issues", label: "Issues", icon: "issue" },
  { href: "/follow-ups", label: "Follow-ups", icon: "followUp" },
  { href: "/agents", label: "Agents", icon: "agent" },
  { href: "/settings", label: "Settings", icon: "settings" },
];

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <WorkspaceProvider
      fallback={<LoadingState label="Loading your workspace…" className="min-h-screen items-center" />}
      errorFallback={(message, retry) => (
        <div className="flex min-h-screen items-center justify-center">
          <ErrorState message={message} onRetry={retry} />
        </div>
      )}
    >
      <Shell>{children}</Shell>
    </WorkspaceProvider>
  );
}

function Shell({ children }: { children: ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const { workspaceId } = useWorkspace();

  return (
    <div className="min-h-screen lg:pl-64">
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-line bg-surface px-4 lg:hidden">
        <Logo />
        <Button variant="ghost" size="sm" aria-label="Open navigation" onClick={() => setMenuOpen(true)}>
          <Icon name="menu" />
        </Button>
      </header>

      {menuOpen && (
        <div
          className="fixed inset-0 z-40 bg-ink/30 lg:hidden"
          aria-hidden="true"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-line bg-surface transition-transform lg:translate-x-0",
          menuOpen ? "translate-x-0" : "-translate-x-full",
        )}
        aria-label="Main navigation"
      >
        <Sidebar onNavigate={() => setMenuOpen(false)} />
      </aside>

      {/* Remount pages when the workspace changes so no data from the previous one lingers. */}
      <main key={workspaceId} className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
        {children}
      </main>
    </div>
  );
}

function Sidebar({ onNavigate }: { onNavigate: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const { profile, membership, setActiveWorkspace, systemInfo } = useWorkspace();
  const [signingOut, setSigningOut] = useState(false);

  async function signOut() {
    setSigningOut(true);
    try {
      await authApi.logout();
    } finally {
      router.replace("/login");
      router.refresh();
    }
  }

  return (
    <>
      <div className="flex h-14 items-center justify-between border-b border-line px-4">
        <Logo />
        <Button
          variant="ghost"
          size="sm"
          className="lg:hidden"
          aria-label="Close navigation"
          onClick={onNavigate}
        >
          <Icon name="close" />
        </Button>
      </div>

      <div className="border-b border-line p-4">
        <label htmlFor="workspace-switcher" className="mb-1.5 block text-xs font-medium text-ink-subtle">
          Workspace
        </label>
        <Select
          id="workspace-switcher"
          value={membership.workspace_id}
          onChange={(event) => setActiveWorkspace(event.target.value)}
        >
          {profile.memberships.map((item) => (
            <option key={item.workspace_id} value={item.workspace_id}>
              {item.workspace_name}
            </option>
          ))}
        </Select>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {NAVIGATION.map((item) => {
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={onNavigate}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                active ? "bg-accent-soft text-accent-ink" : "text-ink-muted hover:bg-canvas hover:text-ink",
              )}
            >
              <Icon name={item.icon} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {systemInfo && !systemInfo.uses_language_model && (
        <p className="mx-4 mb-3 rounded-md bg-warning-soft px-3 py-2 text-xs text-warning">
          Offline mode: agents run a rule-based triage planner, not a language model. Tool actions are real.
        </p>
      )}

      <div className="flex items-center gap-3 border-t border-line p-4">
        <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-accent-soft text-sm font-semibold text-accent-ink">
          {profile.full_name.charAt(0).toUpperCase()}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-ink">{profile.full_name}</p>
          <p className="truncate text-xs text-ink-subtle">{profile.email}</p>
        </div>
        <Button
          variant="ghost"
          size="sm"
          aria-label="Sign out"
          title="Sign out"
          onClick={signOut}
          loading={signingOut}
        >
          {!signingOut && <Icon name="logout" />}
        </Button>
      </div>
    </>
  );
}
