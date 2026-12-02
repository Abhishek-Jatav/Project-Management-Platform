"use client";
import { useParams, usePathname } from "next/navigation";

const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * Reads a dynamic route id (e.g. "projectId") and returns it only if it is a valid UUID.
 * Tolerant of folder-name letter-case differences (common on Windows) by also looking at the URL path.
 */
export function useRouteId(key: string): string | null {
  const params = useParams<Record<string, string | string[]>>();
  const pathname = usePathname();
  const entry = Object.entries(params ?? {}).find(
    ([k]) => k.toLowerCase() === key.toLowerCase(),
  );
  const raw = entry?.[1];
  const fromParams = Array.isArray(raw) ? raw[0] : raw;
  const fromPath = pathname.split("/").filter(Boolean).pop();
  const candidate = fromParams ?? fromPath ?? "";
  return UUID_RE.test(candidate) ? candidate : null;
}
