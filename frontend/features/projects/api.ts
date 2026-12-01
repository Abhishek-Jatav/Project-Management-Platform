import { api } from "@/lib/api";
import type { Project, ProjectDetail } from "@/types";

export const projectsApi = {
  list: async () => (await api.get<Project[]>("/projects")).data,
  get: async (id: string) => (await api.get<ProjectDetail>(`/projects/${id}`)).data,
  create: async (body: { name: string; description: string | null }) => (await api.post<ProjectDetail>("/projects", body)).data,
  update: async (id: string, body: { name: string; description: string | null }) => (await api.put<ProjectDetail>(`/projects/${id}`, body)).data,
  remove: async (id: string) => { await api.delete(`/projects/${id}`); },
  addMember: async (id: string, email: string) => (await api.post<ProjectDetail>(`/projects/${id}/members`, { email })).data,
  removeMember: async (id: string, userId: string) => (await api.delete<ProjectDetail>(`/projects/${id}/members/${userId}`)).data,
};
