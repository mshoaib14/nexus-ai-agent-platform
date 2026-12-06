import { NextResponse, type NextRequest } from "next/server";

import {
  BACKEND_UNAVAILABLE,
  SESSION_COOKIE,
  apiBaseUrl,
  clearSessionCookie,
  errorResponse,
  forwardedFor,
  isSameOrigin,
} from "@/lib/server/session";

const SAFE_SEGMENT = /^[A-Za-z0-9._~-]+$/;
const FORWARDED_RESPONSE_HEADERS = ["content-type", "retry-after", "x-request-id"];

async function forward(request: NextRequest, context: RouteContext<"/api/backend/[...path]">) {
  const { path } = await context.params;
  if (path.some((segment) => !SAFE_SEGMENT.test(segment) || segment === "." || segment === "..")) {
    return errorResponse(400, "bad_request", "Invalid API path");
  }
  if (request.method !== "GET" && !isSameOrigin(request)) {
    return errorResponse(403, "forbidden", "Cross-site request rejected");
  }

  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) {
    return errorResponse(401, "unauthenticated", "Please sign in to continue");
  }

  const headers: Record<string, string> = { Authorization: `Bearer ${token}`, ...forwardedFor(request) };
  const contentType = request.headers.get("content-type");
  if (contentType) headers["Content-Type"] = contentType;

  const hasBody = request.method !== "GET" && request.method !== "DELETE";
  let upstream: Response;
  try {
    upstream = await fetch(`${apiBaseUrl()}/api/v1/${path.join("/")}${request.nextUrl.search}`, {
      method: request.method,
      headers,
      body: hasBody ? await request.arrayBuffer() : undefined,
      cache: "no-store",
    });
  } catch {
    return errorResponse(503, "backend_unavailable", BACKEND_UNAVAILABLE);
  }

  const responseHeaders = new Headers();
  for (const name of FORWARDED_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  const body = upstream.status === 204 ? null : upstream.body;
  const response = new NextResponse(body, { status: upstream.status, headers: responseHeaders });
  if (upstream.status === 401) clearSessionCookie(response);
  return response;
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE };
