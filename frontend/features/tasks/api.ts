import { api } from "@/lib/api";
import type { Task, TaskFilters, TaskPage, TaskPriority, TaskStatus } from "@/types";

export const TASK_PAGE_SIZE = 10;

export interface TaskPayload {
  title: string;
  description: string | null;
  assignee_id: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  due_date: string | null;
}

export const tasksApi = {
  list: async (projectId: string, f: TaskFilters) =>
    (await api.get<TaskPage>(`/projects/${projectId}/tasks`, {
      params: {
        q: f.q || undefined,
        status: f.status || undefined,
        priority: f.priority || undefined,
        page: f.page,
        page_size: TASK_PAGE_SIZE,
      },
    })).data,
  get: async (id: string) => (await api.get<Task>(`/tasks/${id}`)).data,
  create: async (projectId: string, body: TaskPayload) => (await api.post<Task>(`/projects/${projectId}/tasks`, body)).data,
  update: async (id: string, body: TaskPayload) => (await api.put<Task>(`/tasks/${id}`, body)).data,
  remove: async (id: string) => { await api.delete(`/tasks/${id}`); },
};
