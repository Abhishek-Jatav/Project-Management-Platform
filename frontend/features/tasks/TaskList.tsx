import Link from "next/link";
import { PriorityBadge, StatusBadge } from "@/components/ui/Badges";
import { formatDate } from "@/lib/format";
import type { Task, UserSummary } from "@/types";

export function TaskList({ tasks, people }: { tasks: Task[]; people: Map<string, UserSummary> }) {
  return (
    <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
      {tasks.map((t) => (
        <li key={t.id} className="grid gap-2 px-4 py-3 md:grid-cols-[1fr_auto_auto_9rem_8rem] md:items-center md:gap-4">
          <div className="min-w-0">
            <Link href={`/tasks/${t.id}`} className="block truncate font-medium text-indigo-800 underline-offset-2 hover:underline">{t.title}</Link>
            <p className="truncate text-xs text-slate-600">
              Assignee: {t.assignee_id ? (people.get(t.assignee_id)?.name ?? "Former member") : "Unassigned"}
            </p>
          </div>
          <StatusBadge status={t.status} />
          <PriorityBadge priority={t.priority} />
          <p className="text-xs text-slate-700"><span className="md:sr-only">Due: </span>{t.due_date ? `Due ${formatDate(t.due_date)}` : "No due date"}</p>
          <Link href={`/tasks/${t.id}`} className="text-sm text-indigo-800 underline md:text-right" aria-label={`Open task ${t.title}`}>Details</Link>
        </li>
      ))}
    </ul>
  );
}
