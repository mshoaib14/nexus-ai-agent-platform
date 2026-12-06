"use client";

import { useEffect, useRef } from "react";

/** Calls `callback` every `intervalMs` while `active` is true. */
export function usePolling(active: boolean, callback: () => void, intervalMs: number): void {
  const callbackRef = useRef(callback);

  useEffect(() => {
    callbackRef.current = callback;
  });

  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => callbackRef.current(), intervalMs);
    return () => window.clearInterval(timer);
  }, [active, intervalMs]);
}
