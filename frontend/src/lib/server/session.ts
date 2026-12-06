import "server-only";

import type { NextResponse } from "next/server";

export const SESSION_COOKIE = "nexus_session";

export function apiBaseUrl(): string {
  return (process.env.API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");
}

export function setSessionCookie(response: NextResponse, token: string, maxAgeSeconds: number): void {
  response.cookies.set({
    name: SESSION_COOKIE,
    value: token,
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.SESSION_COOKIE_SECURE === "true",
    path: "/",
    maxAge: maxAgeSeconds,
  });
}

export function clearSessionCookie(response: NextResponse): void {
  response.cookies.set({ name: SESSION_COOKIE, value: "", httpOnly: true, path: "/", maxAge: 0 });
}

/** Rejects state-changing requests that were not sent by our own pages (CSRF). */
export function isSameOrigin(request: Request): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return request.method === "GET" || request.method === "HEAD";
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

export function errorResponse(status: number, code: string, message: string): Response {
  return Response.json({ error: { code, message } }, { status });
}

export function forwardedFor(request: Request): Record<string, string> {
  const forwarded = request.headers.get("x-forwarded-for") ?? request.headers.get("x-real-ip");
  return forwarded ? { "X-Forwarded-For": forwarded.split(",")[0].trim() } : {};
}

export const BACKEND_UNAVAILABLE = "The Nexus API is not reachable right now.";
