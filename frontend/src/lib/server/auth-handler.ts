import "server-only";

import { NextResponse } from "next/server";

import {
  BACKEND_UNAVAILABLE,
  apiBaseUrl,
  errorResponse,
  forwardedFor,
  isSameOrigin,
  setSessionCookie,
} from "./session";

interface TokenResponse {
  access_token: string;
  expires_in: number;
}

/**
 * Forwards a login or registration request to the API and stores the returned
 * access token in an httpOnly cookie. The token itself never reaches the browser.
 */
export async function exchangeCredentials(
  request: Request,
  endpoint: "login" | "register",
): Promise<Response> {
  if (!isSameOrigin(request)) {
    return errorResponse(403, "forbidden", "Cross-site request rejected");
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${apiBaseUrl()}/api/v1/auth/${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...forwardedFor(request) },
      body: await request.text(),
      cache: "no-store",
    });
  } catch {
    return errorResponse(503, "backend_unavailable", BACKEND_UNAVAILABLE);
  }

  if (!upstream.ok) {
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { "Content-Type": upstream.headers.get("Content-Type") ?? "application/json" },
    });
  }

  const data = (await upstream.json()) as TokenResponse;
  const response = new NextResponse(null, { status: 204 });
  setSessionCookie(response, data.access_token, data.expires_in);
  return response;
}
