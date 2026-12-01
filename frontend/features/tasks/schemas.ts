import { z } from "zod";
import { TASK_PRIORITIES, TASK_STATUSES, type Task } from "@/types";
import type { TaskPayload } from "@/features/tasks/api";

export const taskSchema = z.object({
  title: z.string().trim().min(1, "Title is required").max(250, "Title must be 250 characters or fewer"),
  description: z.string().max(10000, "Description is too long").optional(),
  assigneeId: z.string().optional(),
  priority: z.enum(TASK_PRIORITIES),
  status: z.enum(TASK_STATUSES),
  dueDate: z.string().optional(),
});
export type TaskFormValues = z.infer<typeof taskSchema>;

export const emptyTaskValues: TaskFormValues = {
  title: "", description: "", assigneeId: "", priority: "Medium", status: "Todo", dueDate: "",
};

export function taskToFormValues(t: Task): TaskFormValues {
  return {
    title: t.title, description: t.description ?? "", assigneeId: t.assignee_id ?? "",
    priority: t.priority, status: t.status, dueDate: t.due_date ?? "",
  };
}

export function formValuesToPayload(v: TaskFormValues): TaskPayload {
  return {
    title: v.title.trim(),
    description: v.description?.trim() ? v.description : null,
    assignee_id: v.assigneeId ? v.assigneeId : null,
    priority: v.priority,
    status: v.status,
    due_date: v.dueDate ? v.dueDate : null,
  };
}
