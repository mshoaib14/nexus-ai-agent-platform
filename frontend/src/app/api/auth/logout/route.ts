import { NextResponse } from "next/server";

import { clearSessionCookie, errorResponse, isSameOrigin } from "@/lib/server/session";

export async function POST(request: Request) {
  if (!isSameOrigin(request)) {
    return errorResponse(403, "forbidden", "Cross-site request rejected");
  }
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookie(response);
  return response;
}
