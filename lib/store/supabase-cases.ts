"use client";

// 검토 건 읽기·만들기(브라우저 Supabase 연결, RLS로 내 것만). 화면은 DB 이름을 모르고 이 함수들만 부른다.
import type { SupabaseClient } from "@supabase/supabase-js";
import { browserSupabase } from "../supabase-browser";
import type { CaseKind, Confirmation, Requirement, ReviewCase, WeeklyConfirmed } from "../types";
import { caseSummary, latestSucceededRun, resultRunOf, toConfirmations, toRequirements, weeklyConfirmed, type CaseRow, type ConfirmationRow, type DetailRows } from "./case-mapping";
import type { RowRefs } from "./confirmation-rows";
import type { RequirementChange } from "./requirement-rows";

export interface Me { id: string; displayName: string; role: "researcher" | "admin" }
export interface RunState { id: string; status: "running" | "succeeded" | "failed"; stepLog: { step: string; status: string; count?: number; seconds?: number }[] }
export interface CaseDetail {
  item: ReviewCase;
  run: RunState | null;
  resultRunId: string | null; // 화면에 보이는 판정의 실행(가장 최근 성공 실행). 없으면 아직 결과가 없다
  documents: { side: string; file_name: string }[];
  testItemCount: number;
  requirements: Requirement[];
  confirmations: Confirmation[];
  reuseResetAt: number; // 이 수만큼 앞선 확정 이력의 재사용 인정은 지난 실행 것이라 현재 값으로 치지 않는다(ERD 4절)
  refs: RowRefs;
}

export function db(): SupabaseClient {
  const client = browserSupabase();
  if (!client) throw new Error("로그인 설정이 없어요(NEXT_PUBLIC_SUPABASE_URL·PUBLISHABLE_KEY). 관리자에게 알려 주세요.");
  return client;
}

// 오류는 무엇을 하다가·왜·어떻게 하면 되는지를 함께 알린다.
export function fail(what: string, error: { message: string } | null): never {
  throw new Error(`${what}에 실패했어요(${error?.message ?? "알 수 없는 오류"}). 잠시 뒤 다시 시도하고, 계속되면 새로고침해 주세요.`);
}

export async function currentUser(): Promise<Me | null> {
  const client = browserSupabase();
  if (!client) return null;
  const { data } = await client.auth.getSession();
  const user = data.session?.user;
  if (!user) return null;
  const { data: profile } = await client.from("profiles").select("display_name, role").eq("id", user.id).maybeSingle();
  return { id: user.id, displayName: profile?.display_name || user.email || "연구원", role: profile?.role === "admin" ? "admin" : "researcher" };
}

const SUMMARY = "id, title, kind, base_product_name, created_at, analysis_runs(id, status, started_at), "
  + "requirements(id, excluded_at, verdicts(verdict, run_id), confirmations(kind, confirmed_verdict, confirmed_at))";

export async function listCases(): Promise<{ cases: ReviewCase[]; weekly: WeeklyConfirmed[] }> {
  const { data, error } = await db().from("review_cases").select(SUMMARY).order("created_at", { ascending: false });
  if (error) fail("검토 건 목록 읽기", error);
  const caseRows = data as unknown as CaseRow[];
  return { cases: caseRows.map(caseSummary), weekly: weeklyConfirmed(caseRows, new Date()) };
}

export async function createCase(input: { title: string; kind: CaseKind; baseProduct?: string }, me: Me): Promise<string> {
  const { data, error } = await db().from("review_cases")
    .insert({ owner_id: me.id, title: input.title, kind: input.kind, base_product_name: input.kind === "carry_over" ? input.baseProduct : null })
    .select("id").single();
  if (error) fail("검토 건 만들기", error);
  return data.id as string;
}

async function rows<T>(query: PromiseLike<{ data: unknown; error: { message: string } | null }>, what: string): Promise<T[]> {
  const { data, error } = await query;
  if (error) fail(what, error);
  return (data ?? []) as T[];
}

export async function latestRun(caseId: string): Promise<RunState | null> {
  const [run] = await rows<{ id: string; status: RunState["status"]; step_log: RunState["stepLog"] | null }>(
    db().from("analysis_runs").select("id, status, step_log").eq("case_id", caseId).order("started_at", { ascending: false }).limit(1),
    "분석 진행 읽기");
  return run ? { id: run.id, status: run.status, stepLog: run.step_log ?? [] } : null;
}

export async function loadCase(caseId: string): Promise<CaseDetail | null> {
  const client = db();
  const [caseRow] = await rows<CaseRow>(client.from("review_cases").select(SUMMARY).eq("id", caseId), "검토 건 읽기");
  if (!caseRow) return null;
  const [run, documents, requirements, tests] = await Promise.all([
    latestRun(caseId),
    rows<{ side: string; file_name: string }>(client.from("documents").select("side, file_name").eq("case_id", caseId), "문서 목록 읽기"),
    rows<DetailRows["requirements"][number]>(client.from("requirements")
      .select("id, req_code, text_original, origin, excluded_at, supersedes_id, source_location").eq("case_id", caseId), "요구사항 읽기"),
    rows<DetailRows["tests"][number]>(client.from("test_items")
      .select("id, test_code, text_original, result, source_location").eq("case_id", caseId), "시험 항목 읽기"),
  ]);
  const ids = requirements.map((r) => r.id);
  const resultRunId = resultRunOf(latestSucceededRun(caseRow.analysis_runs), run);
  const [verdicts, matches, confirmations] = ids.length === 0 || !resultRunId ? [[], [], []] : await Promise.all([
    rows<DetailRows["verdicts"][number]>(client.from("verdicts").select("id, requirement_id, verdict, reasons, missing_conditions, evidence, explanation, risk, bulk_exclude_reasons").eq("run_id", resultRunId), "판정 읽기"),
    rows<DetailRows["matches"][number]>(client.from("matches").select("requirement_id, test_item_id, confidence").eq("run_id", resultRunId), "짝 읽기"),
    rows<ConfirmationRow>(client.from("confirmations").select("requirement_id, kind, confirmed_verdict, confirmed_reasons, confirmed_missing_conditions, reuse_acceptance, confirm_mode, note, confirmed_at").in("requirement_id", ids), "확정 이력 읽기"),
  ]);
  const codeById = Object.fromEntries(requirements.map((r) => [r.id, r.req_code]));
  const verdictIdOf = new Map(verdicts.map((v) => [v.requirement_id, v.id]));
  const refs: RowRefs = Object.fromEntries(requirements.map((r) => [r.req_code, { requirementId: r.id, verdictId: verdictIdOf.get(r.id) ?? null }]));
  return {
    item: caseSummary(caseRow), run, resultRunId, documents, testItemCount: tests.length,
    requirements: toRequirements({ requirements, tests, verdicts, matches }),
    confirmations: toConfirmations(confirmations, codeById), refs,
    reuseResetAt: reuseResetIndex(confirmations, codeById, caseRow.analysis_runs?.find((r) => r.id === resultRunId)?.started_at),
  };
}

export async function saveConfirmations(newRows: Record<string, unknown>[]): Promise<void> {
  if (newRows.length === 0) return;
  const { error } = await db().from("confirmations").insert(newRows);
  if (error) fail("확정 저장", error);
}

// 요구사항 추가·고치기(새 행)·제외 표시. 새 행의 id는 refs에 넣어 이어지는 제외·확정이 같은 행을 가리키게 한다.
export async function saveRequirementChange(change: RequirementChange, refs: RowRefs): Promise<void> {
  if (!change) return;
  if (change.kind === "insert") {
    const { data, error } = await db().from("requirements").insert(change.row).select("id").single();
    if (error) fail(`요구사항 ${change.code} 저장`, error);
    refs[change.code] = { requirementId: data.id as string, verdictId: null };
    return;
  }
  const { error } = await db().from("requirements").update(change.patch).eq("id", change.id);
  if (error) fail("요구사항 제외 표시 저장", error);
}

// 현재 재사용 인정 = 가장 최근 실행 시작 뒤에 적힌 것(ERD 4절). 확정 이력은 시각 순이라 그 앞의 개수를 넘긴다.
function reuseResetIndex(rows: ConfirmationRow[], codeById: Record<string, string>, runStartedAt?: string): number {
  if (!runStartedAt) return 0;
  return rows.filter((r) => codeById[r.requirement_id] && r.confirmed_at < runStartedAt).length;
}
