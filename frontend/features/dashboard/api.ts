import { api } from "@/lib/api";
import type { DashboardSummary } from "@/types";

export const dashboardApi = {
  summary: async () => (await api.get<DashboardSummary>("/dashboard/summary")).data,
};
