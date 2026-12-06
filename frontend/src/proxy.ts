import { NextResponse, type NextRequest } from "next/server";

const SESSION_COOKIE = "nexus_session";
const AUTH_PAGES = ["/login", "/signup"];

// Redirects signed-out visitors away from the app and signed-in users away from
// the auth pages. The API still validates the token on every request; this
// check only decides which page to show.
export function proxy(request: NextRequest) {
  const hasSession = Boolean(request.cookies.get(SESSION_COOKIE)?.value);
  const { pathname, search } = request.nextUrl;

  if (AUTH_PAGES.includes(pathname)) {
    return hasSession ? NextResponse.redirect(new URL("/dashboard", request.url)) : NextResponse.next();
  }
  if (!hasSession) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", `${pathname}${search}`);
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
}

export const config = {
  matcher: [
    "/login",
    "/signup",
    "/dashboard/:path*",
    "/agents/:path*",
    "/tasks/:path*",
    "/approvals/:path*",
    "/issues/:path*",
    "/follow-ups/:path*",
    "/settings/:path*",
  ],
};
