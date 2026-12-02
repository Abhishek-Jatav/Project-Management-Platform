"use client";
import Link from "next/link";
import { PriorityBadge, StatusBadge } from "@/components/ui/Badges";
import { formatDate } from "@/lib/format";
import {
  TASK_STATUSES,
  type Task,
  type TaskStatus,
  type UserSummary,
} from "@/types";

interface Props {
  tasks: Task[];
  people: Map<string, UserSummary>;
  currentUserId: string;
  busyTaskId: string | null;
  onStatusChange: (task: Task, status: TaskStatus) => void;
}

export function TaskList({
  tasks,
  people,
  currentUserId,
  busyTaskId,
  onStatusChange,
}: Props) {
  return (
    <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
      {tasks.map((t) => {
        // UI convenience only: the backend decides who may really update a task.
        const canUpdate =
          t.creator_id === currentUserId || t.assignee_id === currentUserId;
        return (
          <li
            key={t.id}
            className="grid gap-2 px-4 py-3 md:grid-cols-[1fr_9rem_auto_9rem_6rem] md:items-center md:gap-4">
            <div className="min-w-0">
              <Link
                href={`/tasks/${t.id}`}
                className="block truncate font-medium text-indigo-800 underline-offset-2 hover:underline">
                {t.title}
              </Link>
              <p className="truncate text-xs text-slate-600">
                Assignee:{" "}
                {t.assignee_id
                  ? (people.get(t.assignee_id)?.name ?? "Former member")
                  : "Unassigned"}
              </p>
            </div>
            {canUpdate ? (
              <select
                aria-label={`Status of ${t.title}`}
                value={t.status}
                disabled={busyTaskId === t.id}
                onChange={(e) =>
                  onStatusChange(t, e.target.value as TaskStatus)
                }
                className="w-full rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-900 disabled:bg-slate-100">
                {TASK_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            ) : (
              <StatusBadge status={t.status} />
            )}
            <PriorityBadge priority={t.priority} />
            <p className="text-xs text-slate-700">
              <span className="md:sr-only">Due: </span>
              {t.due_date ? `Due ${formatDate(t.due_date)}` : "No due date"}
            </p>
            <Link
              href={`/tasks/${t.id}`}
              className="text-sm text-indigo-800 underline md:text-right"
              aria-label={`Open task ${t.title}`}>
              Details
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
