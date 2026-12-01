"use client";
import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/features/auth/AuthProvider";
import { AppShell } from "@/components/AppShell";
import { Spinner } from "@/components/ui/Spinner";

/** Client-side route protection + application shell. The backend remains the real enforcement point. */
export function AuthGuard({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  useEffect(() => { if (!loading && !user) router.replace("/login"); }, [loading, user, router]);
  if (loading || !user) return <div className="mx-auto max-w-6xl px-4"><Spinner label="Checking your session…" /></div>;
  return <AppShell>{children}</AppShell>;
}
