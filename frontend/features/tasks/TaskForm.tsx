"use client";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Field, inputClass } from "@/components/ui/Field";
import { normalizeError } from "@/lib/api";
import type { TaskPayload } from "@/features/tasks/api";
import { formValuesToPayload, taskSchema, type TaskFormValues } from "@/features/tasks/schemas";
import { TASK_PRIORITIES, TASK_STATUSES, type UserSummary } from "@/types";

interface Props {
  idPrefix: string;
  initial: TaskFormValues;
  assignees: UserSummary[];
  submitLabel: string;
  onSubmit: (payload: TaskPayload) => Promise<void>;
  onCancel?: () => void;
}

const FIELD_MAP: Record<string, keyof TaskFormValues> = {
  title: "title", description: "description", assignee_id: "assigneeId", priority: "priority", status: "status", due_date: "dueDate",
};

export function TaskForm({ idPrefix, initial, assignees, submitLabel, onSubmit, onCancel }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const { register, handleSubmit, setError, watch, formState: { errors, isSubmitting } } = useForm<TaskFormValues>({
    resolver: zodResolver(taskSchema),
    defaultValues: initial,
  });
  const status = watch("status");
  const assigneeId = watch("assigneeId");

  const submit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      await onSubmit(formValuesToPayload(values));
    } catch (e) {
      const err = normalizeError(e);
      for (const [apiField, message] of Object.entries(err.fieldErrors)) {
        const formField = FIELD_MAP[apiField];
        if (formField) setError(formField, { message });
      }
      setFormError(err.message);
    }
  });

  const id = (name: string) => `${idPrefix}-${name}`;
  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {formError && <Alert>{formError}</Alert>}
      <Field id={id("title")} label="Title" error={errors.title?.message}>
        <input id={id("title")} className={inputClass} aria-describedby={`${id("title")}-msg`} aria-invalid={!!errors.title} {...register("title")} />
      </Field>
      <Field id={id("description")} label="Description (optional)" error={errors.description?.message}>
        <textarea id={id("description")} rows={3} className={inputClass} aria-describedby={`${id("description")}-msg`} {...register("description")} />
      </Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field id={id("status")} label="Status" error={errors.status?.message}>
          <select id={id("status")} className={inputClass} {...register("status")}>
            {TASK_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </Field>
        <Field id={id("priority")} label="Priority" error={errors.priority?.message}>
          <select id={id("priority")} className={inputClass} {...register("priority")}>
            {TASK_PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </Field>
        <Field id={id("assignee")} label="Assignee" error={errors.assigneeId?.message} hint="Only project members can be assigned.">
          <select id={id("assignee")} className={inputClass} aria-describedby={`${id("assignee")}-msg`} {...register("assigneeId")}>
            <option value="">Unassigned</option>
            {assignees.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.email})</option>)}
          </select>
        </Field>
        <Field id={id("due")} label="Due date (optional)" error={errors.dueDate?.message}>
          <input id={id("due")} type="date" className={inputClass} {...register("dueDate")} />
        </Field>
      </div>
      {status === "Completed" && !assigneeId && (
        <Alert kind="info">A task needs an assignee before it can be marked Completed. Choose an assignee, or pick another status.</Alert>
      )}
      <div className="flex justify-end gap-2">
        {onCancel && <Button variant="secondary" onClick={onCancel} disabled={isSubmitting}>Cancel</Button>}
        <Button type="submit" loading={isSubmitting}>{submitLabel}</Button>
      </div>
    </form>
  );
}
