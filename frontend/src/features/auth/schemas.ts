import { z } from "zod";

export const MIN_PASSWORD_LENGTH = 10;

export const loginSchema = z.object({
  email: z.email("Enter a valid e-mail address."),
  password: z.string().min(1, "Enter your password."),
});

export const signupSchema = z.object({
  full_name: z.string().trim().min(1, "Enter your name.").max(120, "Use at most 120 characters."),
  email: z.email("Enter a valid e-mail address."),
  password: z
    .string()
    .min(MIN_PASSWORD_LENGTH, `Use at least ${MIN_PASSWORD_LENGTH} characters.`)
    .max(128, "Use at most 128 characters."),
  workspace_name: z.string().trim().min(1, "Name your workspace.").max(120, "Use at most 120 characters."),
});

export type LoginValues = z.infer<typeof loginSchema>;
export type SignupValues = z.infer<typeof signupSchema>;
