"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Field, inputClass } from "@/components/ui/Field";
import { normalizeError } from "@/lib/api";
import { useAuth } from "@/features/auth/AuthProvider";
import { loginSchema, type LoginValues } from "@/features/auth/schemas";

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const { user, login } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  useEffect(() => { if (user) router.replace("/dashboard"); }, [user, router]);

  const submit = handleSubmit(async ({ email, password }) => {
    setError(null);
    try {
      await login(email, password);
      router.replace("/dashboard");
    } catch (e) {
      const err = normalizeError(e);
      // Same message for unknown email and wrong password (no account enumeration).
      setError(err.status === 401 ? "Invalid email or password." : err.message);
    }
  });

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
      <h1 className="mb-6 text-2xl font-bold">Sign in</h1>
      <form onSubmit={submit} noValidate className="space-y-4 rounded-lg border border-slate-200 bg-white p-6">
        {params.get("expired") && <Alert kind="info">Your session has expired. Please sign in again.</Alert>}
        {error && <Alert>{error}</Alert>}
        <Field id="email" label="Email" error={errors.email?.message}>
          <input id="email" type="email" autoComplete="email" className={inputClass} aria-describedby="email-msg" aria-invalid={!!errors.email} {...register("email")} />
        </Field>
        <Field id="password" label="Password" error={errors.password?.message}>
          <input id="password" type="password" autoComplete="current-password" className={inputClass} aria-describedby="password-msg" aria-invalid={!!errors.password} {...register("password")} />
        </Field>
        <Button type="submit" loading={isSubmitting} className="w-full">Sign in</Button>
      </form>
      <p className="mt-4 text-center text-sm text-slate-700">
        No account? <Link href="/register" className="text-indigo-800 underline">Create one</Link>
      </p>
    </main>
  );
}

export default function LoginPage() {
  return <Suspense fallback={null}><LoginForm /></Suspense>;
}
