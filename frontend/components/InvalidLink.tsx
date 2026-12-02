import Link from "next/link";
import { Alert } from "@/components/ui/Alert";

export function InvalidLink({ what }: { what: string }) {
  return (
    <div className="space-y-4">
      <Alert>This {what} link is not valid.</Alert>
      <Link
        href="/projects"
        className="inline-block rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100">
        Back to projects
      </Link>
    </div>
  );
}
