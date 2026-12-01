"use client";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { inputClass } from "@/components/ui/Field";
import { TASK_PRIORITIES, TASK_STATUSES, type TaskFilters, type TaskPriority, type TaskStatus } from "@/types";

interface Props {
  filters: TaskFilters;
  onChange: (patch: Partial<TaskFilters>) => void;
}

export function TaskFiltersBar({ filters, onChange }: Props) {
  const [q, setQ] = useState(filters.q);
  useEffect(() => setQ(filters.q), [filters.q]);

  // Debounced search; changing criteria resets pagination to page 1.
  useEffect(() => {
    if (q === filters.q) return;
    const t = setTimeout(() => onChange({ q, page: 1 }), 350);
    return () => clearTimeout(t);
  }, [q, filters.q, onChange]);

  const active = !!(filters.q || filters.status || filters.priority);
  return (
    <form role="search" aria-label="Filter tasks" onSubmit={(e) => e.preventDefault()} className="grid gap-3 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end">
      <div>
        <label htmlFor="task-search" className="mb-1 block text-sm font-medium">Search</label>
        <input id="task-search" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search title or description" className={inputClass} />
      </div>
      <div>
        <label htmlFor="task-status-filter" className="mb-1 block text-sm font-medium">Status</label>
        <select id="task-status-filter" value={filters.status} onChange={(e) => onChange({ status: e.target.value as TaskStatus | "", page: 1 })} className={inputClass}>
          <option value="">All statuses</option>
          {TASK_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>
      <div>
        <label htmlFor="task-priority-filter" className="mb-1 block text-sm font-medium">Priority</label>
        <select id="task-priority-filter" value={filters.priority} onChange={(e) => onChange({ priority: e.target.value as TaskPriority | "", page: 1 })} className={inputClass}>
          <option value="">All priorities</option>
          {TASK_PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
        </select>
      </div>
      <Button variant="secondary" disabled={!active} onClick={() => { setQ(""); onChange({ q: "", status: "", priority: "", page: 1 }); }}>Clear filters</Button>
    </form>
  );
}
