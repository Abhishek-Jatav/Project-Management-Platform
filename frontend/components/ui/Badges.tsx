import type { TaskPriority, TaskStatus } from "@/types";

const statusStyle: Record<TaskStatus, { cls: string; icon: string }> = {
  Todo: { cls: "bg-slate-100 text-slate-800 border-slate-400", icon: "○" },
  "In Progress": { cls: "bg-amber-50 text-amber-900 border-amber-500", icon: "◐" },
  Completed: { cls: "bg-green-50 text-green-900 border-green-600", icon: "✓" },
};
const priorityStyle: Record<TaskPriority, { cls: string; icon: string }> = {
  Low: { cls: "bg-slate-50 text-slate-800 border-slate-300", icon: "▽" },
  Medium: { cls: "bg-sky-50 text-sky-900 border-sky-400", icon: "◇" },
  High: { cls: "bg-red-50 text-red-900 border-red-500", icon: "△" },
};
const base = "inline-flex items-center gap-1 whitespace-nowrap rounded border px-2 py-0.5 text-xs font-medium";

// Text + symbol + colour: colour is never the only signal.
export function StatusBadge({ status }: { status: TaskStatus }) {
  const s = statusStyle[status];
  return <span className={`${base} ${s.cls}`}><span aria-hidden>{s.icon}</span>{status}</span>;
}
export function PriorityBadge({ priority }: { priority: TaskPriority }) {
  const s = priorityStyle[priority];
  return <span className={`${base} ${s.cls}`}><span aria-hidden>{s.icon}</span>{priority}</span>;
}
