"use client";
import { Suspense, useCallback, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Pagination } from "@/components/ui/Pagination";
import { Spinner } from "@/components/ui/Spinner";
import { InvalidLink } from "@/components/InvalidLink";
import { PageHeader } from "@/components/PageHeader";
import { normalizeError } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";
import { useRouteId } from "@/lib/useRouteId";
import { formatDate } from "@/lib/format";
import { useAuth } from "@/features/auth/AuthProvider";
import { projectsApi } from "@/features/projects/api";
import { MemberManager } from "@/features/projects/MemberManager";
import { ProjectForm } from "@/features/projects/ProjectForm";
import { projectPeople } from "@/features/projects/people";
import { TASK_PAGE_SIZE, tasksApi } from "@/features/tasks/api";
import { emptyTaskValues } from "@/features/tasks/schemas";
import { TaskFiltersBar } from "@/features/tasks/TaskFiltersBar";
import { TaskForm } from "@/features/tasks/TaskForm";
import { TaskList } from "@/features/tasks/TaskList";
import {
  TASK_PRIORITIES,
  TASK_STATUSES,
  type ProjectDetail,
  type Task,
  type TaskFilters,
  type TaskPriority,
  type TaskStatus,
} from "@/types";

function readFilters(sp: URLSearchParams): TaskFilters {
  const status = sp.get("status") ?? "";
  const priority = sp.get("priority") ?? "";
  const page = Number.parseInt(sp.get("page") ?? "1", 10);
  return {
    q: sp.get("q") ?? "",
    status: (TASK_STATUSES as readonly string[]).includes(status)
      ? (status as TaskStatus)
      : "",
    priority: (TASK_PRIORITIES as readonly string[]).includes(priority)
      ? (priority as TaskPriority)
      : "",
    page: Number.isFinite(page) && page > 0 ? page : 1,
  };
}

function ProjectView({ projectId }: { projectId: string }) {
  const router = useRouter();
  const { user } = useAuth();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const filters = useMemo(
    () => readFilters(new URLSearchParams(searchParams.toString())),
    [searchParams],
  );

  const [editing, setEditing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [creatingTask, setCreatingTask] = useState(false);
  const [busyTaskId, setBusyTaskId] = useState<string | null>(null);
  const [flash, setFlash] = useState<{
    kind: "success" | "error";
    text: string;
  } | null>(null);

  const project = useLoad(() => projectsApi.get(projectId), [projectId]);
  const tasks = useLoad(
    () => tasksApi.list(projectId, filters),
    [projectId, filters.q, filters.status, filters.priority, filters.page],
  );

  // Filters live in the URL so a refresh or shared link (within the same access boundary) restores them.
  const updateFilters = useCallback(
    (patch: Partial<TaskFilters>) => {
      const next = { ...filters, ...patch };
      const p = new URLSearchParams();
      if (next.q) p.set("q", next.q);
      if (next.status) p.set("status", next.status);
      if (next.priority) p.set("priority", next.priority);
      if (next.page > 1) p.set("page", String(next.page));
      const qs = p.toString();
      router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
    },
    [filters, pathname, router],
  );

  const people = useMemo(
    () => (project.data ? projectPeople(project.data) : []),
    [project.data],
  );
  const peopleMap = useMemo(
    () => new Map(people.map((u) => [u.id, u])),
    [people],
  );

  if (project.loading && !project.data)
    return <Spinner label="Loading project…" />;
  if (project.error || !project.data) {
    const status = project.error?.status;
    return (
      <div className="space-y-4">
        <Alert>
          {status === 403
            ? "You do not have access to this project."
            : status === 404
              ? "This project is unavailable."
              : (project.error?.message ?? "Could not load the project.")}
        </Alert>
        <div className="flex gap-2">
          <Link
            href="/projects"
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100">
            Back to projects
          </Link>
          {status !== 403 && status !== 404 && (
            <Button variant="secondary" onClick={() => void project.reload()}>
              Try again
            </Button>
          )}
        </div>
      </div>
    );
  }

  const p: ProjectDetail = project.data;
  const setProject = (next: ProjectDetail) => project.setData(next);

  const deleteProject = async () => {
    setDeleteBusy(true);
    try {
      await projectsApi.remove(p.id);
      router.replace("/projects");
    } catch (e) {
      setFlash({ kind: "error", text: normalizeError(e).message });
      setDeleteBusy(false);
      setDeleting(false);
    }
  };

  // Inline status change from the task list. The API enforces who may do it and the completion rule.
  const changeStatus = async (task: Task, status: TaskStatus) => {
    setBusyTaskId(task.id);
    setFlash(null);
    try {
      await tasksApi.updateStatus(task.id, status);
      setFlash({
        kind: "success",
        text: `"${task.title}" moved to ${status}.`,
      });
    } catch (e) {
      setFlash({ kind: "error", text: normalizeError(e).message });
    } finally {
      await tasks.reload(); // always show the real server state (reverts the dropdown on failure)
      setBusyTaskId(null);
    }
  };

  const total = tasks.data?.total ?? 0;
  const hasFilters = !!(filters.q || filters.status || filters.priority);

  return (
    <>
      <PageHeader
        title={p.name}
        crumbs={[{ label: "Projects", href: "/projects" }, { label: p.name }]}
        subtitle={`Owner: ${p.owner.name} · Created ${formatDate(p.created_at)}`}
        actions={
          p.is_owner ? (
            <>
              <Button variant="secondary" onClick={() => setEditing(true)}>
                Edit project
              </Button>
              <Button variant="danger" onClick={() => setDeleting(true)}>
                Delete project
              </Button>
            </>
          ) : undefined
        }
      />
      {flash && (
        <div className="mb-4">
          <Alert kind={flash.kind}>{flash.text}</Alert>
        </div>
      )}
      <p className="mb-6 whitespace-pre-line text-sm text-slate-800">
        {p.description || "No description provided."}
      </p>

      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <section
          aria-labelledby="tasks-heading"
          className="order-2 space-y-4 lg:order-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="tasks-heading" className="text-lg font-semibold">
              Tasks
            </h2>
            <Button onClick={() => setCreatingTask(true)}>New task</Button>
          </div>
          <TaskFiltersBar filters={filters} onChange={updateFilters} />
          {tasks.loading && !tasks.data && <Spinner label="Loading tasks…" />}
          {tasks.error && (
            <div className="space-y-3">
              <Alert>{tasks.error.message}</Alert>
              <Button variant="secondary" onClick={() => void tasks.reload()}>
                Try again
              </Button>
            </div>
          )}
          {tasks.data && tasks.data.items.length === 0 && (
            <EmptyState
              title={
                hasFilters ? "No tasks match your filters" : "No tasks yet"
              }>
              {hasFilters ? (
                <p>Try changing or clearing the filters.</p>
              ) : (
                <p>Create the first task for this project.</p>
              )}
            </EmptyState>
          )}
          {tasks.data && tasks.data.items.length > 0 && (
            <div aria-busy={tasks.loading}>
              <TaskList
                tasks={tasks.data.items}
                people={peopleMap}
                currentUserId={user?.id ?? ""}
                busyTaskId={busyTaskId}
                onStatusChange={(t, s) => void changeStatus(t, s)}
              />
            </div>
          )}
          {tasks.data && total > 0 && (
            <Pagination
              page={tasks.data.page}
              pageSize={TASK_PAGE_SIZE}
              total={total}
              onChange={(page) => updateFilters({ page })}
            />
          )}
        </section>
        <div className="order-1 lg:order-2">
          <MemberManager project={p} onChanged={setProject} />
        </div>
      </div>

      {editing && (
        <Modal title="Edit project" onClose={() => setEditing(false)}>
          <ProjectForm
            submitLabel="Save changes"
            initial={{ name: p.name, description: p.description ?? "" }}
            onCancel={() => setEditing(false)}
            onSubmit={async (v) => {
              setProject(await projectsApi.update(p.id, v));
              setEditing(false);
              setFlash({ kind: "success", text: "Project updated." });
            }}
          />
        </Modal>
      )}
      {deleting && (
        <ConfirmDialog
          title="Delete this project?"
          confirmLabel="Delete project"
          busy={deleteBusy}
          onConfirm={() => void deleteProject()}
          onCancel={() => setDeleting(false)}>
          <p>
            This permanently deletes <strong>{p.name}</strong>,{" "}
            <strong>all of its tasks</strong> and its{" "}
            <strong>membership records</strong>. This cannot be undone.
          </p>
        </ConfirmDialog>
      )}
      {creatingTask && (
        <Modal title="New task" onClose={() => setCreatingTask(false)}>
          <TaskForm
            idPrefix="new-task"
            initial={emptyTaskValues}
            assignees={people}
            submitLabel="Create task"
            onCancel={() => setCreatingTask(false)}
            onSubmit={async (payload) => {
              await tasksApi.create(p.id, payload);
              setCreatingTask(false);
              setFlash({ kind: "success", text: "Task created." });
              if (filters.page !== 1) updateFilters({ page: 1 });
              else void tasks.reload();
            }}
          />
        </Modal>
      )}
    </>
  );
}

export default function ProjectPage() {
  const projectId = useRouteId("projectId");
  if (!projectId) return <InvalidLink what="project" />;
  return (
    <Suspense fallback={<Spinner label="Loading project…" />}>
      <ProjectView projectId={projectId} />
    </Suspense>
  );
}
