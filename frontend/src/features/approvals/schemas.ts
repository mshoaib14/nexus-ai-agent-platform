import { z } from "zod";

export const decisionSchema = z.object({
  comment: z.string().trim().max(1000, "Use at most 1000 characters."),
});
