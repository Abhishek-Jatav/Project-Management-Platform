import type { ReactNode } from "react";

export const inputClass =
  "block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-500 disabled:bg-slate-100";

interface Props {
  id: string;
  label: string;
  error?: string | undefined;
  hint?: string;
  children: ReactNode;
}

/** Label + control + help/validation text. The control must use `id` and aria-describedby `${id}-msg`. */
export function Field({ id, label, error, hint, children }: Props) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-slate-800">{label}</label>
      {children}
      {hint && !error && <p id={`${id}-msg`} className="text-xs text-slate-600">{hint}</p>}
      {error && <p id={`${id}-msg`} role="alert" className="text-xs font-medium text-red-700">{error}</p>}
    </div>
  );
}
