// The single browser-side API client. Every call goes through the Next.js proxy at
// /api/backend, which attaches the access token from the httpOnly session cookie,
// so the token is never readable by JavaScript.

export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

interface ApiErrorBody {
  error: { code: string; message: string; details?: unknown };
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function toFieldErrors(details: unknown): Record<string, string> {
  if (!Array.isArray(details)) return {};
  const errors: Record<string, string> = {};
  for (const detail of details) {
    if (detail && typeof detail.field === "string" && typeof detail.message === "string") {
      errors[detail.field] ??= detail.message.replace(/^Value error, /, "");
    }
  }
  return errors;
}

async function parseError(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as ApiErrorBody;
    return new ApiError(
      response.status,
      body.error.code,
      body.error.message,
      toFieldErrors(body.error.details),
    );
  } catch {
    return new ApiError(response.status, "unknown_error", "Something went wrong. Please try again.");
  }
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { ...init, cache: "no-store" });
  } catch {
    throw new ApiError(0, "network_error", "Could not reach the server. Check your connection.");
  }
  if (response.status === 401 && !path.startsWith("/api/auth/")) {
    // The session expired: a full page load clears all client state before sign-in.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign(`/login?next=${encodeURIComponent(window.location.pathname)}`);
  }
  if (!response.ok) throw await parseError(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const backend = (path: string): string => `/api/backend/${path}`;

export function jsonBody(method: "POST" | "PATCH", body: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}

export function query(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

/** Path prefix for resources that belong to a workspace. */
export const inWorkspace = (workspaceId: string, path: string): string =>
  backend(`workspaces/${workspaceId}/${path}`);
