"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Field, inputClass } from "@/components/ui/Field";
import { normalizeError } from "@/lib/api";
import { useAuth } from "@/features/auth/AuthProvider";
import { registerSchema, type RegisterValues } from "@/features/auth/schemas";

export default function RegisterPage() {
  const router = useRouter();
  const { user, register: registerUser } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const { register, handleSubmit, setError: setFieldError, formState: { errors, isSubmitting } } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { name: "", email: "", password: "", confirmPassword: "" },
  });

  useEffect(() => { if (user) router.replace("/dashboard"); }, [user, router]);

  const submit = handleSubmit(async ({ name, email, password }) => {
    setError(null);
    try {
      await registerUser(name, email, password); // registers, then signs in
      router.replace("/dashboard");
    } catch (e) {
      const err = normalizeError(e);
      if (err.status === 409) setFieldError("email", { message: "An account with this email already exists." });
      else {
        for (const f of ["name", "email", "password"] as const) {
          const msg = err.fieldErrors[f];
          if (msg) setFieldError(f, { message: msg });
        }
        setError(err.message);
      }
    }
  });

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
      <h1 className="mb-6 text-2xl font-bold">Create your account</h1>
      <form onSubmit={submit} noValidate className="space-y-4 rounded-lg border border-slate-200 bg-white p-6">
        {error && <Alert>{error}</Alert>}
        <Field id="name" label="Name" error={errors.name?.message}>
          <input id="name" autoComplete="name" className={inputClass} aria-describedby="name-msg" aria-invalid={!!errors.name} {...register("name")} />
        </Field>
        <Field id="email" label="Email" error={errors.email?.message}>
          <input id="email" type="email" autoComplete="email" className={inputClass} aria-describedby="email-msg" aria-invalid={!!errors.email} {...register("email")} />
        </Field>
        <Field id="password" label="Password" error={errors.password?.message} hint="At least 8 characters.">
          <input id="password" type="password" autoComplete="new-password" className={inputClass} aria-describedby="password-msg" aria-invalid={!!errors.password} {...register("password")} />
        </Field>
        <Field id="confirmPassword" label="Confirm password" error={errors.confirmPassword?.message}>
          <input id="confirmPassword" type="password" autoComplete="new-password" className={inputClass} aria-describedby="confirmPassword-msg" aria-invalid={!!errors.confirmPassword} {...register("confirmPassword")} />
        </Field>
        <Button type="submit" loading={isSubmitting} className="w-full">Create account</Button>
      </form>
      <p className="mt-4 text-center text-sm text-slate-700">
        Already registered? <Link href="/login" className="text-indigo-800 underline">Sign in</Link>
      </p>
    </main>
  );
}
