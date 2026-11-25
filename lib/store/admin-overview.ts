// 관리자 홈·구성원 화면의 DB 값 → 화면 모양. 순수 함수만 두고 DB를 부르는 일은 supabase-admin.ts가 한다.
// 관리자는 남의 검토 건 내용을 보지 않으므로 여기 값은 모두 건수·이름·역할·상태뿐이다.
import type { Role, VerdictCounts, WeeklyConfirmed } from "../types.ts";

export interface AdminOverview {
  members: { active: number; inactive: number; admin: number; researcher: number };
  cases: { total: number; finished: number; inProgress: number; notStarted: number };
  requirements: { total: number; confirmed: number };
  verdicts: VerdictCounts;
  weekly: WeeklyConfirmed[];
}

export interface MemberRow {
  id: string;
  name: string;
  role: Role;
  status: "active" | "inactive";
}

type Obj = Record<string, unknown>;

function count(source: Obj, key: string, where: string): number {
  const value = Number(source[key]);
  if (!Number.isFinite(value) || value < 0) throw new Error(`관리자 집계 값이 올바르지 않아요(${where}.${key}). 관리자에게 알려 주세요.`);
  return value;
}

function section(raw: unknown, key: string): Obj {
  const value = raw && typeof raw === "object" ? (raw as Obj)[key] : undefined;
  if (!value || typeof value !== "object") throw new Error(`관리자 집계에 ${key} 항목이 없어요. DB 집계 함수(admin_overview) 버전을 확인해 주세요.`);
  return value as Obj;
}

export function parseOverview(raw: unknown): AdminOverview {
  const members = section(raw, "members");
  const cases = section(raw, "cases");
  const requirements = section(raw, "requirements");
  const verdicts = section(raw, "verdicts");
  const weekly = (raw as Obj).weekly;
  if (!Array.isArray(weekly)) throw new Error("관리자 집계에 weekly 항목이 없어요. DB 집계 함수(admin_overview) 버전을 확인해 주세요.");
  return {
    members: { active: count(members, "active", "members"), inactive: count(members, "inactive", "members"), admin: count(members, "admin", "members"), researcher: count(members, "researcher", "members") },
    cases: { total: count(cases, "total", "cases"), finished: count(cases, "finished", "cases"), inProgress: count(cases, "in_progress", "cases"), notStarted: count(cases, "not_started", "cases") },
    requirements: { total: count(requirements, "total", "requirements"), confirmed: count(requirements, "confirmed", "requirements") },
    verdicts: {
      satisfied: count(verdicts, "satisfied", "verdicts"), partial: count(verdicts, "partial", "verdicts"),
      missing: count(verdicts, "missing", "verdicts"), needs_review: count(verdicts, "needs_review", "verdicts"),
    },
    weekly: weekly.map((week) => ({ label: String((week as Obj).label), confirmed: count(week as Obj, "confirmed", "weekly") })),
  };
}

export interface ProfileDbRow {
  id: string;
  display_name: string | null;
  role: string;
  is_active: boolean;
}

// 이름이 비어 있으면 "이름 없음"으로 보이게 하고, 사용 중인 사람을 위에, 이름순으로 둔다.
export function memberRows(rows: ProfileDbRow[]): MemberRow[] {
  return rows
    .map((row) => ({
      id: row.id,
      name: row.display_name?.trim() || "이름 없음",
      role: (row.role === "admin" ? "admin" : "researcher") as Role,
      status: (row.is_active ? "active" : "inactive") as MemberRow["status"],
    }))
    .sort((a, b) => (a.status === b.status ? a.name.localeCompare(b.name, "ko") : a.status === "active" ? -1 : 1));
}
