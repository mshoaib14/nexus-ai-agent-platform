"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError } from "@/lib/api/client";

export interface ResourceState<T> {
  data: T | undefined;
  error: string | null;
  loading: boolean;
  reload: () => Promise<void>;
  setData: (update: T | ((current: T | undefined) => T)) => void;
}

/**
 * Loads data with `loader`, re-running whenever `key` changes. Passing a
 * null key skips loading. Stale responses from an earlier key are ignored.
 */
export function useResource<T>(key: string | null, loader: () => Promise<T>): ResourceState<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(key !== null);
  const loaderRef = useRef(loader);
  const requestId = useRef(0);

  useEffect(() => {
    loaderRef.current = loader;
  });

  const load = useCallback(async (showLoading: boolean) => {
    const id = ++requestId.current;
    if (showLoading) setLoading(true);
    try {
      const result = await loaderRef.current();
      if (id === requestId.current) {
        setData(result);
        setError(null);
      }
    } catch (caught) {
      if (id === requestId.current) {
        setError(caught instanceof ApiError ? caught.message : "Something went wrong while loading data.");
      }
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (key === null) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loading starts when the key changes
    void load(true);
  }, [key, load]);

  const reload = useCallback(() => load(false), [load]);
  const update = useCallback((value: T | ((current: T | undefined) => T)) => {
    setData((current) => (typeof value === "function" ? (value as (c: T | undefined) => T)(current) : value));
  }, []);

  return { data, error, loading, reload, setData: update };
}
