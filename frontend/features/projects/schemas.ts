import { z } from "zod";

export const projectSchema = z.object({
  name: z.string().trim().min(1, "Project name is required").max(200, "Name must be 200 characters or fewer"),
  description: z.string().max(5000, "Description is too long").optional(),
});
export type ProjectValues = z.infer<typeof projectSchema>;

export const memberSchema = z.object({
  email: z.string().trim().min(1, "Email is required").email("Enter a valid email address"),
});
export type MemberValues = z.infer<typeof memberSchema>;
