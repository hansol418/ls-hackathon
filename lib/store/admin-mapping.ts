// 확정 이력·판정 기준표의 DB 행 → 화면 모양. 순수 함수만 두고 DB를 부르는 일은 supabase-admin.ts가 한다.
import { CONFIRMED_LABEL, REASON_LABEL, REUSE_LABEL } from "../case-state.ts";
import type { CriteriaRow, EvidenceLevel, HistoryEntry, PartFamily } from "../mock-admin.ts";
import type { ConfirmedVerdict, Reason, ReuseAcceptance } from "../types.ts";

const AI_VERDICT_LABEL: Record<string, string> = { satisfied: "충족", partial: "부분 검증", missing: "누락", needs_review: "확인 필요" };
const KST_MS = 9 * 60 * 60 * 1000;
const kstMinute = (iso: string) => new Date(new Date(iso).getTime() + KST_MS).toISOString().slice(0, 16).replace("T", " ");

export interface HistoryRow {
  id: string;
  kind: string;
  confirmed_verdict: string | null;
  confirmed_reasons: unknown;
  reuse_acceptance: string | null;
  confirm_mode: string | null;
  note: string | null;
  confirmed_at: string;
  requirements: { req_code: string; review_cases: { title: string } | null } | null;
  verdicts: { verdict: string } | null;
  profiles: { display_name: string | null } | null;
}

function reasonText(raw: unknown): string {
  if (!Array.isArray(raw)) return "";
  const labels = raw.map((code) => REASON_LABEL[code as Reason] ?? String(code));
  return labels.length ? ` (${labels.join(", ")})` : "";
}

function summaryOf(row: HistoryRow): string {
  if (row.kind === "verdict_confirmed") {
    const label = CONFIRMED_LABEL[row.confirmed_verdict as ConfirmedVerdict] ?? String(row.confirmed_verdict ?? "");
    return `판정 확정: ${label}${reasonText(row.confirmed_reasons)}${row.confirm_mode === "bulk" ? " (일괄)" : ""}`;
  }
  if (row.kind === "reuse_recorded") return `재사용 인정: ${REUSE_LABEL[row.reuse_acceptance as ReuseAcceptance] ?? row.reuse_acceptance ?? ""}`;
  return "다시 검토 열기";
}

// 최신 기록이 위로 온다(추가만 하는 기록이라 시각 내림차순이 곧 흐름이다).
export function historyEntries(rows: HistoryRow[]): HistoryEntry[] {
  return [...rows]
    .sort((a, b) => b.confirmed_at.localeCompare(a.confirmed_at))
    .map((row, index) => ({
      id: rows.length - index,
      at: kstMinute(row.confirmed_at),
      caseTitle: row.requirements?.review_cases?.title ?? "(삭제된 검토 건)",
      requirementId: row.requirements?.req_code ?? "-",
      kind: row.kind as HistoryEntry["kind"],
      summary: summaryOf(row),
      aiVerdict: row.verdicts ? AI_VERDICT_LABEL[row.verdicts.verdict] : undefined,
      by: row.profiles?.display_name || "이름 없음",
      note: row.note ?? undefined,
    }));
}

export interface CriteriaDbRow {
  id: string;
  part_family: string;
  standard: string;
  clause: string;
  condition_key: string;
  min: number | string | null;
  min_inclusive: boolean | null;
  max: number | string | null;
  max_inclusive: boolean | null;
  value: number | string | null;
  unit: string | null;
  source_url: string | null;
  evidence_level: string;
  version_label: string;
}

const optionalNumber = (value: number | string | null): number | undefined => (value === null || value === "" ? undefined : Number(value));

export function criteriaRows(rows: CriteriaDbRow[]): CriteriaRow[] {
  return rows.map((row) => ({
    id: row.id,
    partFamily: row.part_family as PartFamily,
    standard: row.standard,
    clause: row.clause,
    conditionKey: row.condition_key,
    min: optionalNumber(row.min),
    minInclusive: row.min_inclusive ?? undefined,
    max: optionalNumber(row.max),
    maxInclusive: row.max_inclusive ?? undefined,
    value: optionalNumber(row.value),
    unit: row.unit ?? "",
    sourceUrl: row.source_url ?? "",
    level: row.evidence_level as EvidenceLevel,
    version: row.version_label,
  }));
}
