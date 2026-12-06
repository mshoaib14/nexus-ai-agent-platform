import { z } from "zod";

export function taskSchema(maxInputChars: number) {
  return z.object({
    agent_id: z.string().min(1, "Choose an agent."),
    title: z.string().trim().min(3, "Use at least 3 characters.").max(200, "Use at most 200 characters."),
    input: z
      .string()
      .trim()
      .min(1, "Paste the complaints or notes the agent should work on.")
      .max(maxInputChars, `Use at most ${maxInputChars.toLocaleString("en-US")} characters.`),
  });
}

export type TaskValues = z.infer<ReturnType<typeof taskSchema>>;
