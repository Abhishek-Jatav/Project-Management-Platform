"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Spinner } from "@/components/ui/Spinner";
import { PageHeader } from "@/components/PageHeader";
import { useLoad } from "@/lib/useLoad";
import { formatDate } from "@/lib/format";
import { useAuth } from "@/features/auth/AuthProvider";
import { projectsApi } from "@/features/projects/api";
import { ProjectForm } from "@/features/projects/ProjectForm";

export default function ProjectsPage() {
  const router = useRouter();
  const { user } = useAuth();
  const [creating, setCreating] = useState(false);
  const { data, error, loading, reload } = useLoad(
    () => projectsApi.list(),
    [],
  );

  return (
    <>
      <PageHeader
        title="Projects"
        subtitle="Projects you own or have been added to."
        actions={<Button onClick={() => setCreating(true)}>New project</Button>}
      />
      {loading && !data && <Spinner label="Loading projects…" />}
      {error && (
        <div className="space-y-3">
          <Alert>{error.message}</Alert>
          <Button variant="secondary" onClick={() => void reload()}>
            Try again
          </Button>
        </div>
      )}
      {data && data.length === 0 && (
        <EmptyState title="No projects yet">
          <p>Create a project to start organising tasks with your team.</p>
          <Button className="mt-4" onClick={() => setCreating(true)}>
            Create a project
          </Button>
        </EmptyState>
      )}
      {data && data.length > 0 && (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.map((p) => (
            <li
              key={p.id}
              className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="flex items-start justify-between gap-2">
                <h2 className="font-semibold">
                  <Link
                    href={`/projects/${p.id}`}
                    className="text-indigo-800 underline-offset-2 hover:underline">
                    {p.name}
                  </Link>
                </h2>
                <span
                  className={`shrink-0 rounded border px-2 py-0.5 text-xs font-medium ${p.owner_id === user?.id ? "border-indigo-400 bg-indigo-50 text-indigo-900" : "border-slate-300 bg-slate-50 text-slate-800"}`}>
                  {p.owner_id === user?.id ? "Owner" : "Member"}
                </span>
              </div>
              <p className="mt-2 line-clamp-2 text-sm text-slate-700">
                {p.description || "No description."}
              </p>
              <p className="mt-3 text-xs text-slate-600">
                Created {formatDate(p.created_at)}
              </p>
            </li>
          ))}
        </ul>
      )}
      {creating && (
        <Modal title="New project" onClose={() => setCreating(false)}>
          <ProjectForm
            submitLabel="Create project"
            onCancel={() => setCreating(false)}
            onSubmit={async (v) => {
              const p = await projectsApi.create(v);
              router.push(`/projects/${p.id}`);
            }}
          />
        </Modal>
      )}
    </>
  );
}
