import { Button } from "@/components/ui/Button";

interface Props {
  page: number;
  pageSize: number;
  total: number;
  onChange: (page: number) => void;
}

export function Pagination({ page, pageSize, total, onChange }: Props) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);
  return (
    <nav aria-label="Pagination" className="flex flex-wrap items-center justify-between gap-3 pt-4 text-sm text-slate-700">
      <p aria-live="polite">Showing {from}–{to} of {total}</p>
      <div className="flex items-center gap-2">
        <Button variant="secondary" onClick={() => onChange(page - 1)} disabled={page <= 1}>Previous</Button>
        <span>Page {page} of {pages}</span>
        <Button variant="secondary" onClick={() => onChange(page + 1)} disabled={page >= pages}>Next</Button>
      </div>
    </nav>
  );
}
