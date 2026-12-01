export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-3 py-10 text-sm text-slate-700">
      <span aria-hidden className="h-5 w-5 animate-spin rounded-full border-2 border-indigo-700 border-t-transparent" />
      {label}
    </div>
  );
}
