// DB 행(Supabase) → 화면 모양. 순수 함수만 두고 DB를 부르는 일은 supabase-cases.ts가 한다.
import type {
  BulkExcludeReason, CaseKind, Confirmation, ConfirmationKind, ConfirmedVerdict, MissingCondition, Reason, Requirement,
  ReuseAcceptance, ReviewCase, TestEvidence, Verdict, VerdictCounts, WeeklyConfirmed,
} from "../types.ts";

type Source = Record<string, unknown> | null | undefined;
type LatestConfirmation = { kind: string; confirmed_verdict: string | null; confirmed_at: string };

export interface CaseRow {
  id: string;
  title: string;
  kind: string;
  base_product_name: string | null;
  created_at: string;
  analysis_runs?: { id: string; status: string; started_at: string }[];
  requirements: {
    id: string; excluded_at: string | null; verdicts: { verdict: string; run_id?: string }[]; confirmations: LatestConfirmation[];
  }[];
}

// 다시 분석하면 성공 실행이 여러 개다. 현재 판정은 가장 최근 성공 실행의 판정이다(ERD 0009).
export function latestSucceededRun(runs: CaseRow["analysis_runs"]): string | undefined {
  return (runs ?? []).filter((r) => r.status === "succeeded").sort((a, b) => a.started_at.localeCompare(b.started_at)).at(-1)?.id;
}

const KST_MS = 9 * 60 * 60 * 1000;
const kst = (iso: string) => new Date(new Date(iso).getTime() + KST_MS).toISOString();
export const kstMinute = (iso: string) => kst(iso).slice(0, 16).replace("T", " ");

// 현재 판정 = 판정 확정·다시 열기 중 마지막이 판정 확정이면 그 확정 값, 아니면 AI·규칙 판정(ERD 6절, case_progress 뷰와 같은 규칙)
function confirmedOf(confirmations: LatestConfirmation[]): ConfirmedVerdict | null {
  const latest = confirmations
    .filter((c) => c.kind === "verdict_confirmed" || c.kind === "reopened")
    .sort((a, b) => a.confirmed_at.localeCompare(b.confirmed_at))
    .at(-1);
  return latest?.kind === "verdict_confirmed" ? (latest.confirmed_verdict as ConfirmedVerdict) : null;
}

export function caseSummary(row: CaseRow): ReviewCase {
  const counts: VerdictCounts = { satisfied: 0, partial: 0, missing: 0, needs_review: 0 };
  let confirmed = 0;
  const runId = latestSucceededRun(row.analysis_runs);
  for (const requirement of row.requirements) {
    const current = runId ? requirement.verdicts.find((v) => v.run_id === runId) : requirement.verdicts[0];
    const aiVerdict = current?.verdict as Verdict | undefined;
    if (requirement.excluded_at || !aiVerdict) continue;
    const decided = confirmedOf(requirement.confirmations);
    if (decided) confirmed += 1;
    counts[decided ?? aiVerdict] += 1;
  }
  return {
    id: row.id, title: row.title, kind: row.kind as CaseKind, baseProduct: row.base_product_name ?? undefined,
    counts, confirmed, updatedAt: kst(row.created_at).slice(0, 10),
  };
}

function where(source: Source): string {
  if (!source) return "";
  const parts: string[] = [];
  if (source.section) parts.push(`${source.section}절`);
  if (source.sheet) parts.push(`${source.sheet} 시트`);
  if (source.row) parts.push(`${source.row}행`);
  if (source.page) parts.push(`${source.page}쪽`);
  if (source.version) parts.push(String(source.version));
  return parts.join(" ");
}

export function sourceText(source: Source): string {
  if (!source) return "";
  return [source.document_id ? String(source.document_id) : "", where(source)].filter(Boolean).join(" ");
}

export interface DetailRows {
  requirements: {
    id: string; req_code: string; text_original: string; origin: string; excluded_at: string | null; supersedes_id?: string | null;
    source_location: Source;
  }[];
  tests: { id: string; test_code: string; text_original: string; result: string; source_location: Source }[];
  verdicts: {
    id: string; requirement_id: string; verdict: string; reasons: unknown; missing_conditions: unknown;
    evidence: { used_test_item_ids?: string[]; notes?: string[] } | null; explanation: string | null; risk: string | null;
    bulk_exclude_reasons: unknown;
  }[];
  matches: { requirement_id: string; test_item_id: string; confidence: number }[];
}

const list = <T>(value: unknown): T[] => (Array.isArray(value) ? (value as T[]) : []);

function testEvidence(rows: DetailRows, requirementId: string): TestEvidence[] | undefined {
  const tests = new Map(rows.tests.map((t) => [t.id, t]));
  const evidence = rows.matches
    .filter((m) => m.requirement_id === requirementId && tests.has(m.test_item_id))
    .sort((a, b) => b.confidence - a.confidence)
    .map((m) => {
      const test = tests.get(m.test_item_id)!;
      return { testId: test.test_code, result: test.result as TestEvidence["result"], doc: String(test.source_location?.document_id ?? ""),
        where: where(test.source_location), quote: test.text_original, marks: [] };
    });
  return evidence.length ? evidence : undefined;
}

// 수정본(supersedes_id)이 가리키는 원본은 제외로 보인다(ERD: 원본은 남기고 새 행이 대신한다). 연구원이 넣은 행은 출처 문서가 없다.
export function toRequirements(rows: DetailRows): Requirement[] {
  const verdictOf = new Map(rows.verdicts.map((v) => [v.requirement_id, v]));
  const codeOf = new Map(rows.requirements.map((r) => [r.id, r.req_code]));
  const superseded = new Set(rows.requirements.map((r) => r.supersedes_id).filter(Boolean));
  return [...rows.requirements].sort((a, b) => a.req_code.localeCompare(b.req_code)).map((row) => {
    const verdict = verdictOf.get(row.id);
    const confidences = rows.matches.filter((m) => m.requirement_id === row.id).map((m) => m.confidence);
    const manual = row.origin === "manual";
    return {
      id: row.req_code, text: row.text_original, origin: manual ? "manual" : "ai", excluded: Boolean(row.excluded_at) || superseded.has(row.id),
      supersedes: row.supersedes_id ? codeOf.get(row.supersedes_id) : undefined,
      verdict: (verdict?.verdict ?? "needs_review") as Verdict, reasons: list<Reason>(verdict?.reasons),
      missing: list<MissingCondition>(verdict?.missing_conditions), matchConfidence: confidences.length ? Math.max(...confidences) : 0,
      bulkExclude: list<BulkExcludeReason>(verdict?.bulk_exclude_reasons), usedTestItemIds: verdict?.evidence?.used_test_item_ids ?? [],
      engineNotes: verdict?.evidence?.notes ?? [],
      requirementEvidence: manual && !row.source_location
        ? { doc: "연구원이 직접 추가", where: "-", quote: row.text_original, marks: [] }
        : { doc: String(row.source_location?.document_id ?? ""), where: where(row.source_location), quote: row.text_original, marks: [] },
      testEvidence: testEvidence(rows, row.id), explanation: verdict?.explanation ?? undefined, risk: verdict?.risk ?? undefined,
    };
  });
}

export interface ConfirmationRow {
  requirement_id: string; kind: string; confirmed_verdict: string | null; confirmed_reasons: unknown; confirmed_missing_conditions: unknown;
  reuse_acceptance: string | null; confirm_mode: string | null; note: string | null; confirmed_at: string;
}

// 확정 이력(오래된 것부터). 화면의 요구 번호(R-001)로 바꾸고, 이 검토 건에 없는 요구의 기록은 뺀다.
export function toConfirmations(rows: ConfirmationRow[], codeById: Record<string, string>): Confirmation[] {
  return rows
    .filter((row) => codeById[row.requirement_id])
    .sort((a, b) => a.confirmed_at.localeCompare(b.confirmed_at))
    .map((row, index) => ({
      id: index + 1, requirementId: codeById[row.requirement_id], kind: row.kind as ConfirmationKind,
      verdict: (row.confirmed_verdict ?? undefined) as ConfirmedVerdict | undefined,
      reasons: row.confirmed_reasons ? list<Reason>(row.confirmed_reasons) : undefined,
      missing: row.confirmed_missing_conditions ? list<MissingCondition>(row.confirmed_missing_conditions) : undefined,
      reuse: (row.reuse_acceptance ?? undefined) as ReuseAcceptance | undefined,
      mode: (row.confirm_mode ?? undefined) as Confirmation["mode"], note: row.note ?? undefined, at: kstMinute(row.confirmed_at),
    }));
}

const WEEK_MS = 7 * 24 * 60 * 60 * 1000;

// 한국 날짜의 월요일 0시(UTC 시각으로 바꾼 값). 주별 확정 추이의 칸 기준이다.
function mondayKst(time: number): number {
  const local = new Date(time + KST_MS);
  const day = (local.getUTCDay() + 6) % 7; // 월=0
  return Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate() - day) - KST_MS;
}

// 최근 6주 동안 주마다 판정을 확정한 수(다시 열기·재사용 인정은 세지 않는다). now는 바깥에서 넣는다(같은 입력이면 같은 결과).
export function weeklyConfirmed(rows: CaseRow[], now: Date, weeks = 6): WeeklyConfirmed[] {
  const thisWeek = mondayKst(now.getTime());
  const starts = Array.from({ length: weeks }, (_, i) => thisWeek - (weeks - 1 - i) * WEEK_MS);
  const counts = starts.map(() => 0);
  for (const requirement of rows.flatMap((row) => row.requirements)) {
    for (const c of requirement.confirmations) {
      if (c.kind !== "verdict_confirmed") continue;
      const index = starts.indexOf(mondayKst(new Date(c.confirmed_at).getTime()));
      if (index >= 0) counts[index] += 1;
    }
  }
  return starts.map((start, i) => {
    const label = new Date(start + KST_MS);
    return { label: `${label.getUTCMonth() + 1}/${label.getUTCDate()}`, confirmed: counts[i] };
  });
}

type LatestRun = { id: string; status: "running" | "succeeded" | "failed"; stepLog: { step: string; status: string }[] } | null;

// 화면에 보일 판정의 실행. 성공 실행이 있으면 그것(다시 분석 중에도 이전 결과를 보인다). 첫 분석이 진행 중이면
// 판정 단계가 끝난 순간부터 그 실행의 판정을 보인다 — 설명 단계(약 9초)를 기다리지 않고 표를 먼저 띄운다(시연 속도).
export function resultRunOf(succeededId: string | undefined, latest: LatestRun): string | null {
  if (succeededId) return succeededId;
  const judged = latest?.status === "running" && latest.stepLog.some((s) => s.step === "judge" && s.status === "done");
  return judged ? latest.id : null;
}
