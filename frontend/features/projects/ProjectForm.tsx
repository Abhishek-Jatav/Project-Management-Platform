"use client";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Field, inputClass } from "@/components/ui/Field";
import { normalizeError } from "@/lib/api";
import { projectSchema, type ProjectValues } from "@/features/projects/schemas";

interface Props {
  initial?: ProjectValues;
  submitLabel: string;
  onSubmit: (v: { name: string; description: string | null }) => Promise<void>;
  onCancel: () => void;
}

export function ProjectForm({ initial, submitLabel, onSubmit, onCancel }: Props) {
  const [formError, setFormError] = useState<string | null>(null);
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<ProjectValues>({
    resolver: zodResolver(projectSchema),
    defaultValues: initial ?? { name: "", description: "" },
  });

  const submit = handleSubmit(async (v) => {
    setFormError(null);
    try {
      await onSubmit({ name: v.name.trim(), description: v.description?.trim() ? v.description : null });
    } catch (e) {
      const err = normalizeError(e);
      if (err.fieldErrors.name) setError("name", { message: err.fieldErrors.name });
      if (err.fieldErrors.description) setError("description", { message: err.fieldErrors.description });
      setFormError(err.message);
    }
  });

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {formError && <Alert>{formError}</Alert>}
      <Field id="project-name" label="Project name" error={errors.name?.message}>
        <input id="project-name" className={inputClass} aria-describedby="project-name-msg" aria-invalid={!!errors.name} {...register("name")} />
      </Field>
      <Field id="project-description" label="Description (optional)" error={errors.description?.message}>
        <textarea id="project-description" rows={3} className={inputClass} aria-describedby="project-description-msg" {...register("description")} />
      </Field>
      <div className="flex justify-end gap-2">
        <Button variant="secondary" onClick={onCancel} disabled={isSubmitting}>Cancel</Button>
        <Button type="submit" loading={isSubmitting}>{submitLabel}</Button>
      </div>
    </form>
  );
}
