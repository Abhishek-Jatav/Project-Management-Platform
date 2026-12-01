import type { ProjectDetail, UserSummary } from "@/types";

/** Owner + members, de-duplicated. These are the people who can be assigned tasks. */
export function projectPeople(p: ProjectDetail): UserSummary[] {
  const seen = new Set<string>();
  const out: UserSummary[] = [];
  for (const u of [p.owner, ...p.members.map((m) => m.user)]) {
    if (!seen.has(u.id)) { seen.add(u.id); out.push(u); }
  }
  return out;
}
