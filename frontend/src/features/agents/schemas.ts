import { z } from "zod";

export const agentSchema = z.object({
  name: z.string().trim().min(2, "Use at least 2 characters.").max(80, "Use at most 80 characters."),
  description: z.string().trim().max(500, "Use at most 500 characters."),
  instructions: z
    .string()
    .trim()
    .min(20, "Describe the agent's job in at least 20 characters.")
    .max(8000, "Use at most 8000 characters."),
  allowed_tools: z.array(z.string()),
});

export type AgentValues = z.infer<typeof agentSchema>;
