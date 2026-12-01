"use client";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { Field, inputClass } from "@/components/ui/Field";
import { normalizeError } from "@/lib/api";
import { projectsApi } from "@/features/projects/api";
import { memberSchema, type MemberValues } from "@/features/projects/schemas";
import type { ProjectDetail, UserSummary } from "@/types";

interface Props {
  project: ProjectDetail;
  onChanged: (p: ProjectDetail) => void;
}

export function MemberManager({ project, onChanged }: Props) {
  const [notice, setNotice] = useState<{ kind: "success" | "error"; text: string } | null>(null);
  const [removing, setRemoving] = useState<UserSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm<MemberValues>({
    resolver: zodResolver(memberSchema),
    defaultValues: { email: "" },
  });

  const add = handleSubmit(async ({ email }) => {
    setNotice(null);
    try {
      const updated = await projectsApi.addMember(project.id, email);
      onChanged(updated);
      reset();
      setNotice({ kind: "success", text: `${email} was added to the project.` });
    } catch (e) {
      const err = normalizeError(e);
      if (err.status === 404) setError("email", { message: "No registered user has this email address." });
      else if (err.status === 409) setError("email", { message: "This user is already a member." });
      else setNotice({ kind: "error", text: err.message });
    }
  });

  const confirmRemove = async () => {
    if (!removing) return;
    setBusy(true);
    try {
      const updated = await projectsApi.removeMember(project.id, removing.id);
      onChanged(updated);
      setNotice({ kind: "success", text: `${removing.name} was removed from the project.` });
    } catch (e) {
      setNotice({ kind: "error", text: normalizeError(e).message });
    } finally {
      setBusy(false);
      setRemoving(null);
    }
  };

  return (
    <section aria-labelledby="members-heading" className="rounded-lg border border-slate-200 bg-white p-4">
      <h2 id="members-heading" className="mb-3 text-lg font-semibold">Members</h2>
      {notice && <div className="mb-3"><Alert kind={notice.kind}>{notice.text}</Alert></div>}
      <ul className="divide-y divide-slate-100">
        <li className="flex items-center justify-between gap-2 py-2 text-sm">
          <span><span className="font-medium">{project.owner.name}</span> <span className="text-slate-600">({project.owner.email})</span></span>
          <span className="rounded border border-indigo-400 bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-900">Owner</span>
        </li>
        {project.members.map((m) => (
          <li key={m.user.id} className="flex items-center justify-between gap-2 py-2 text-sm">
            <span><span className="font-medium">{m.user.name}</span> <span className="text-slate-600">({m.user.email})</span></span>
            {project.is_owner && (
              <Button variant="secondary" onClick={() => setRemoving(m.user)} aria-label={`Remove ${m.user.name} from project`}>Remove</Button>
            )}
          </li>
        ))}
      </ul>
      {project.members.length === 0 && <p className="py-2 text-sm text-slate-600">No other members yet.</p>}

      {project.is_owner && (
        <form onSubmit={add} noValidate className="mt-4 flex flex-col gap-2 sm:flex-row sm:items-start">
          <div className="flex-1">
            <Field id="member-email" label="Add member by email" error={errors.email?.message} hint="The person must already have an account.">
              <input id="member-email" type="email" autoComplete="off" className={inputClass} aria-describedby="member-email-msg" aria-invalid={!!errors.email} {...register("email")} />
            </Field>
          </div>
          <Button type="submit" loading={isSubmitting} className="sm:mt-6">Add member</Button>
        </form>
      )}

      {removing && (
        <ConfirmDialog title="Remove member?" confirmLabel="Remove member" busy={busy} onConfirm={() => void confirmRemove()} onCancel={() => setRemoving(null)}>
          <p><strong>{removing.name}</strong> will lose access to this project and its tasks. Tasks already assigned to them keep that assignment until the owner changes it.</p>
        </ConfirmDialog>
      )}
    </section>
  );
}
