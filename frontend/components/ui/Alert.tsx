import type { ReactNode } from "react";

const tone = {
  error: "border-red-300 bg-red-50 text-red-900",
  success: "border-green-300 bg-green-50 text-green-900",
  info: "border-sky-300 bg-sky-50 text-sky-900",
} as const;
const prefix = { error: "Error:", success: "Success:", info: "Note:" } as const;

export function Alert({ kind = "error", children }: { kind?: keyof typeof tone; children: ReactNode }) {
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded-md border px-4 py-3 text-sm ${tone[kind]}`}>
      <span className="font-semibold">{prefix[kind]}</span> {children}
    </div>
  );
}
