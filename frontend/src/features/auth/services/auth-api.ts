import { jsonBody, request } from "@/lib/api/client";

import type { LoginValues, SignupValues } from "../schemas";

// These routes are handled by the Next.js server, which keeps the token in an httpOnly cookie.
export const authApi = {
  login: (values: LoginValues) => request<void>("/api/auth/login", jsonBody("POST", values)),
  register: (values: SignupValues) => request<void>("/api/auth/register", jsonBody("POST", values)),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),
};
