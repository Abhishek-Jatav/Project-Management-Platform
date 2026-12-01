import type { ReactNode } from "react";
import { AuthGuard } from "@/features/auth/AuthGuard";

export default function AppLayout({ children }: { children: ReactNode }) {
  return <AuthGuard>{children}</AuthGuard>;
}
