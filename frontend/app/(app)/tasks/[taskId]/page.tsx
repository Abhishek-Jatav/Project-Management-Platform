"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/Alert";
import { PriorityBadge, StatusBadge } from "@/components/ui/Badges";
import { Button } from "@/components/ui/Button";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { Spinner } from "@/components/ui/Spinner";
import { InvalidLink } from "@/components/InvalidLink";
import { PageHeader } from "@/components/PageHeader";
import { normalizeError } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";
import { useRouteId } from "@/lib/useRouteId";
import { useAuth } from "@/features/auth/AuthProvider";
import { projectsApi } from "@/features/projects/api";
import { projectPeople } from "@/features/projects/people";
import { tasksApi } from "@/features/tasks/api";
import { taskToFormValues } from "@/features/tasks/schemas";
import { TaskForm } from "@/features/tasks/TaskForm";
import type { Task, UserSummary } from "@/types";

function TaskDetail({ taskId }: { taskId: string }) {
  const router = useRouter();
  const { user } = useAuth();
  const [flash, setFlash] = useState<{
    kind: "success" | "error";
    text: string;
  } | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [busy, setBusy] = useState(false);

  const { data, error, loading, reload, setData } = useLoad(async () => {
    const task = await tasksApi.get(taskId);
    const project = await projectsApi.get(task.project_id);
    return { task, project };
  }, [taskId]);

  const people = useMemo(
    () => (data ? projectPeople(data.project) : []),
    [data],
  );
  const byId = useMemo(() => new Map(people.map((u) => [u.id, u])), [people]);

  if (loading && !data) return <Spinner label="Loading task…" />;
  if (error || !data) {
    return (
      <div className="space-y-4">
        <Alert>
          {error?.status === 403
            ? "You do not have access to this task."
            : (error?.message ?? "Could not load the task.")}
        </Alert>
        <div className="flex gap-2">
          <Link
            href="/projects"
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100">
            Back to projects
          </Link>
          {error && error.status !== 403 && error.status !== 404 && (
            <Button variant="secondary" onClick={() => void reload()}>
              Try again
            </Button>
          )}
        </div>
      </div>
    );
  }

  const { task, project } = data;
  const name = (id: string | null): string =>
    id ? (byId.get(id)?.name ?? "Former member") : "Unassigned";
  // UI convenience only: the backend PBAC engine is the authority.
  const canUpdate =
    user !== null &&
    (task.creator_id === user.id || task.assignee_id === user.id);
  const canDelete = project.is_owner && task.status === "Todo";

  // Keep a retained (former-member) assignee selectable so saving other fields does not clear it.
  const assignees: UserSummary[] =
    task.assignee_id && !byId.has(task.assignee_id)
      ? [
          ...people,
          {
            id: task.assignee_id,
            name: "Former member",
            email: "no longer in project",
          },
        ]
      : people;

  const remove = async () => {
    setBusy(true);
    try {
      await tasksApi.remove(task.id);
      router.replace(`/projects/${project.id}`);
    } catch (e) {
      setFlash({ kind: "error", text: normalizeError(e).message });
      setBusy(false);
      setDeleting(false);
    }
  };

  return (
    <>
      <PageHeader
        title={task.title}
        crumbs={[
          { label: "Projects", href: "/projects" },
          { label: project.name, href: `/projects/${project.id}` },
          { label: task.title },
        ]}
        actions={
          canDelete ? (
            <Button variant="danger" onClick={() => setDeleting(true)}>
              Delete task
            </Button>
          ) : undefined
        }
      />
      {flash && (
        <div className="mb-4">
          <Alert kind={flash.kind}>{flash.text}</Alert>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
        <section
          aria-labelledby="details-heading"
          className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 id="details-heading" className="mb-3 text-lg font-semibold">
            Details
          </h2>
          <dl className="grid grid-cols-[8rem_1fr] gap-x-3 gap-y-3 text-sm">
            <dt className="font-medium text-slate-700">Project</dt>
            <dd>
              <Link
                href={`/projects/${project.id}`}
                className="text-indigo-800 underline">
                {project.name}
              </Link>
            </dd>
            <dt className="font-medium text-slate-700">Status</dt>
            <dd>
              <StatusBadge status={task.status} />
            </dd>
            <dt className="font-medium text-slate-700">Priority</dt>
            <dd>
              <PriorityBadge priority={task.priority} />
            </dd>
            <dt className="font-medium text-slate-700">Creator</dt>
            <dd>{name(task.creator_id)}</dd>
            <dt className="font-medium text-slate-700">Assignee</dt>
            <dd>{name(task.assignee_id)}</dd>
            <dt className="font-medium text-slate-700">Due date</dt>
            <dd>{formatDate(task.due_date)}</dd>
            <dt className="font-medium text-slate-700">Created</dt>
            <dd>{formatDateTime(task.created_at)}</dd>
            <dt className="font-medium text-slate-700">Updated</dt>
            <dd>{formatDateTime(task.updated_at)}</dd>
            <dt className="font-medium text-slate-700">Description</dt>
            <dd className="whitespace-pre-line">
              {task.description || "No description."}
            </dd>
          </dl>
        </section>

        <section
          aria-labelledby="edit-heading"
          className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 id="edit-heading" className="mb-3 text-lg font-semibold">
            Edit task
          </h2>
          {canUpdate ? (
            <TaskForm
              key={task.updated_at}
              idPrefix="edit-task"
              initial={taskToFormValues(task)}
              assignees={assignees}
              submitLabel="Save changes"
              onSubmit={async (payload) => {
                const updated: Task = await tasksApi.update(task.id, payload);
                setData({ task: updated, project });
                setFlash({ kind: "success", text: "Task saved." });
              }}
            />
          ) : (
            <p className="text-sm text-slate-700">
              Only the task creator or the assignee can edit this task.
            </p>
          )}
          {!canDelete && project.is_owner && task.status !== "Todo" && (
            <p className="mt-4 text-xs text-slate-600">
              Tasks can only be deleted while their status is Todo.
            </p>
          )}
        </section>
      </div>

      {deleting && (
        <ConfirmDialog
          title="Delete this task?"
          confirmLabel="Delete task"
          busy={busy}
          onConfirm={() => void remove()}
          onCancel={() => setDeleting(false)}>
          <p>
            The task <strong>{task.title}</strong> will be permanently deleted.
          </p>
        </ConfirmDialog>
      )}
    </>
  );
}

export default function TaskDetailPage() {
  const taskId = useRouteId("taskId");
  if (!taskId) return <InvalidLink what="task" />;
  return <TaskDetail taskId={taskId} />;
}
