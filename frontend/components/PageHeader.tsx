import Link from "next/link";
import type { ReactNode } from "react";

export interface Crumb { label: string; href?: string }

export function PageHeader({ title, crumbs, actions, subtitle }: { title: string; crumbs?: Crumb[]; actions?: ReactNode; subtitle?: string }) {
  return (
    <div className="mb-6">
      {crumbs && (
        <nav aria-label="Breadcrumb" className="mb-2 text-sm text-slate-600">
          <ol className="flex flex-wrap gap-1">
            {crumbs.map((c, i) => (
              <li key={`${c.label}-${i}`} className="flex gap-1">
                {c.href ? <Link href={c.href} className="underline hover:text-slate-900">{c.label}</Link> : <span aria-current="page">{c.label}</span>}
                {i < crumbs.length - 1 && <span aria-hidden>/</span>}
              </li>
            ))}
          </ol>
        </nav>
      )}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-slate-700">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </div>
    </div>
  );
}
