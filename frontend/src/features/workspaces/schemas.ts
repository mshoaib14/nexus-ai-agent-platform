import { z } from "zod";

export const workspaceNameSchema = z.object({
  name: z.string().trim().min(1, "Enter a workspace name.").max(120, "Use at most 120 characters."),
});

export const webhookSchema = z.object({
  team_webhook_url: z
    .string()
    .trim()
    .max(2000, "Use at most 2000 characters.")
    .refine((value) => value === "" || /^https?:\/\/\S+$/i.test(value), "Enter a full http(s) URL."),
});

export const memberSchema = z.object({
  email: z.email("Enter a valid e-mail address."),
  role: z.enum(["admin", "member"]),
});
