export const TASK_STATUSES = ["Todo", "In Progress", "Completed"] as const;
export const TASK_PRIORITIES = ["Low", "Medium", "High"] as const;
export type TaskStatus = (typeof TASK_STATUSES)[number];
export type TaskPriority = (typeof TASK_PRIORITIES)[number];

export interface User {
  id: string;
  name: string;
  email: string;
  created_at: string;
}
export interface UserSummary {
  id: string;
  name: string;
  email: string;
}
export interface Project {
  id: string;
  name: string;
  description: string | null;
  owner_id: string;
  created_at: string;
  updated_at: string;
}
export interface Member {
  user: UserSummary;
  added_at: string;
}
export interface ProjectDetail extends Project {
  owner: UserSummary;
  members: Member[];
  is_owner: boolean;
}
export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  creator_id: string;
  assignee_id: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string | null;
  created_at: string;
  updated_at: string;
}
export interface TaskPage {
  items: Task[];
  page: number;
  page_size: number;
  total: number;
}
export interface DashboardSummary {
  total_projects: number;
  active_projects: number;
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
}
export interface TaskFilters {
  q: string;
  status: TaskStatus | "";
  priority: TaskPriority | "";
  page: number;
}
