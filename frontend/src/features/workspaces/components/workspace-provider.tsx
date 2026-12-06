"use client";

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import { useResource } from "@/hooks/use-resource";

import { workspacesApi } from "../services/workspaces-api";
import { MANAGER_ROLES, type Membership, type Profile, type SystemInfo } from "../types";

const ACTIVE_WORKSPACE_KEY = "nexus.activeWorkspace";

export interface WorkspaceContextValue {
  profile: Profile;
  systemInfo: SystemInfo | undefined;
  membership: Membership;
  workspaceId: string;
  canManage: boolean;
  setActiveWorkspace: (workspaceId: string) => void;
  refreshProfile: () => Promise<void>;
}

export const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function useWorkspace(): WorkspaceContextValue {
  const workspace = useContext(WorkspaceContext);
  if (!workspace) throw new Error("useWorkspace must be used inside <WorkspaceProvider>");
  return workspace;
}

function readStoredWorkspace(): string | null {
  try {
    return window.localStorage.getItem(ACTIVE_WORKSPACE_KEY);
  } catch {
    return null;
  }
}

interface WorkspaceProviderProps {
  children: ReactNode;
  fallback: ReactNode;
  errorFallback: (message: string, retry: () => void) => ReactNode;
}

export function WorkspaceProvider({ children, fallback, errorFallback }: WorkspaceProviderProps) {
  const profile = useResource("profile", workspacesApi.me);
  const systemInfo = useResource("system-info", workspacesApi.systemInfo);
  const [selectedId, setSelectedId] = useState<string | null>(() =>
    typeof window === "undefined" ? null : readStoredWorkspace(),
  );

  const setActiveWorkspace = useCallback((workspaceId: string) => {
    setSelectedId(workspaceId);
    try {
      window.localStorage.setItem(ACTIVE_WORKSPACE_KEY, workspaceId);
    } catch {
      // Storage can be unavailable (private mode); the choice then lasts for this tab only.
    }
  }, []);

  const value = useMemo<WorkspaceContextValue | null>(() => {
    if (!profile.data || profile.data.memberships.length === 0) return null;
    const memberships = profile.data.memberships;
    const membership = memberships.find((m) => m.workspace_id === selectedId) ?? memberships[0];
    return {
      profile: profile.data,
      systemInfo: systemInfo.data,
      membership,
      workspaceId: membership.workspace_id,
      canManage: MANAGER_ROLES.includes(membership.role),
      setActiveWorkspace,
      refreshProfile: profile.reload,
    };
  }, [profile.data, profile.reload, systemInfo.data, selectedId, setActiveWorkspace]);

  if (profile.error) return errorFallback(profile.error, () => void profile.reload());
  if (!value) return fallback;
  return <WorkspaceContext value={value}>{children}</WorkspaceContext>;
}
