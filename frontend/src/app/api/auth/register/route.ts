import { exchangeCredentials } from "@/lib/server/auth-handler";

export async function POST(request: Request) {
  return exchangeCredentials(request, "register");
}
