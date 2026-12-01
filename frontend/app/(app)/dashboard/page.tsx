"use client";
import Link from "next/link";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { PageHeader } from "@/components/PageHeader";
import { useLoad } from "@/lib/useLoad";
import { dashboardApi } from "@/features/dashboard/api";
import { useAuth } from "@/features/auth/AuthProvider";

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, error, loading, reload } = useLoad(() => dashboardApi.summary(), []);

  const cards = data
    ? [
        { label: "Total projects", value: data.total_projects, note: "Projects you own or belong to" },
        { label: "Active projects", value: data.active_projects, note: "Visible, non-deleted projects" },
        { label: "Total tasks", value: data.total_tasks, note: "Tasks in your projects" },
        { label: "Completed tasks", value: data.completed_tasks, note: "Status: Completed" },
        { label: "Pending tasks", value: data.pending_tasks, note: "Status: Todo or In Progress" },
      ]
    : [];

  return (
    <>
      <PageHeader title="Dashboard" subtitle={user ? `Welcome back, ${user.name}.` : undefined}
        actions={<Link href="/projects" className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100">View projects</Link>} />
      {loading && !data && <Spinner label="Loading summary…" />}
      {error && (
        <div className="space-y-3">
          <Alert>{error.message}</Alert>
          <Button variant="secondary" onClick={() => void reload()}>Try again</Button>
        </div>
      )}
      {data && (
        <section aria-label="Summary counts">
          <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {cards.map((c) => (
              <div key={c.label} className="rounded-lg border border-slate-200 bg-white p-5">
                <dt className="text-sm font-medium text-slate-700">{c.label}</dt>
                <dd className="mt-1 text-3xl font-bold text-slate-900">{c.value}</dd>
                <p className="mt-1 text-xs text-slate-600">{c.note}</p>
              </div>
            ))}
          </dl>
          {data.total_projects === 0 && (
            <p className="mt-6 text-sm text-slate-700">
              You have no projects yet. <Link href="/projects" className="text-indigo-800 underline">Create your first project</Link>.
            </p>
          )}
        </section>
      )}
    </>
  );
}
