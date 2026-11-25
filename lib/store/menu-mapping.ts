// 확정 이력(HIST-01)·판정 기준표(ADM-02) 메뉴의 DB 행 → 화면 모양. 순수 함수만 둔다.
import { CONFIRMED_LABEL, REASON_LABEL, REUSE_LABEL } from "../case-state.ts";
import type { CriteriaRow, EvidenceLevel, HistoryEntry, PartFamily } from "../mock-admin.ts";
import type { ConfirmedVerdict, Reason, ReuseAcceptance, Verdict } from "../types.ts";
import { kstMinute } from "./case-mapping.ts";

export interface CriteriaDbRow {
  id: string; part_family: string; standard: string; clause: string; condition_key: string;
  min: number | string | null; min_inclusive: boolean | null; max: number | string | null; max_inclusive: boolean | null;
  value: number | string | null; unit: string; source_url: string | null; evidence_level: string; version_label: string | null;
}

const LEVELS: EvidenceLevel[] = ["confirmed", "researched", "assumed"];
// numeric 열은 PostgREST 설정에 따라 글자로 올 수 있어 숫자로 맞춘다
const num = (value: number | string | null) => (value === null || value === "" ? undefined : Number(value));
const flag = (value: boolean | null) => (value === null ? undefined : value);

// 새 판이 들어와도 앞 판 행은 이력으로 남는다. 화면은 엔진과 같이 가장 최신 판만 보인다(engine/adapters/criteria_rows.py).
export function toCriteriaRows(rows: CriteriaDbRow[]): CriteriaRow[] {
  const latest = rows.reduce((max, row) => ((row.version_label ?? "") > max ? row.version_label ?? "" : max), "");
  return rows.filter((row) => (row.version_label ?? "") === latest).map((row) => ({
    id: row.id, partFamily: row.part_family as PartFamily, standard: row.standard, clause: row.clause, conditionKey: row.condition_key,
    min: num(row.min), minInclusive: flag(row.min_inclusive), max: num(row.max), maxInclusive: flag(row.max_inclusive),
    value: num(row.value), unit: row.unit, sourceUrl: row.source_url ?? "",
    level: LEVELS.includes(row.evidence_level as EvidenceLevel) ? (row.evidence_level as EvidenceLevel) : "assumed",
    version: row.version_label ?? "",
  }));
}

export interface HistoryDbRow {
  id: string; kind: string; confirmed_verdict: string | null; confirmed_reasons: unknown; confirmed_missing_conditions: unknown;
  reuse_acceptance: string | null; confirm_mode: string | null; note: string | null; confirmed_at: string;
  requirements: { req_code: string; review_cases: { title: string } | null } | null;
  verdicts: { verdict: string } | null;
  profiles: { display_name: string } | null;
}

const AI_LABEL: Record<Verdict, string> = { satisfied: "충족", partial: "부분 검증", missing: "누락", needs_review: "확인 필요" };

function summary(row: HistoryDbRow): string {
  if (row.kind === "reuse_recorded") return `재사용 인정: ${REUSE_LABEL[row.reuse_acceptance as ReuseAcceptance] ?? row.reuse_acceptance}`;
  if (row.kind === "reopened") return "다시 검토 열기";
  const reasons = (Array.isArray(row.confirmed_reasons) ? (row.confirmed_reasons as Reason[]) : []).map((r) => REASON_LABEL[r] ?? r);
  const detail = row.confirm_mode === "bulk" ? "일괄" : reasons.join(", ");
  const verdict = CONFIRMED_LABEL[row.confirmed_verdict as ConfirmedVerdict] ?? row.confirmed_verdict;
  return detail ? `판정 확정: ${verdict} (${detail})` : `판정 확정: ${verdict}`;
}

// 내 검토 건 전체의 확정 기록(추가만 하는 기록). 최신이 위로 오고, 번호는 오래된 것부터 1.
export function toHistoryEntries(rows: HistoryDbRow[]): HistoryEntry[] {
  return [...rows]
    .sort((a, b) => a.confirmed_at.localeCompare(b.confirmed_at))
    .map((row, index) => ({
      id: index + 1, at: kstMinute(row.confirmed_at), caseTitle: row.requirements?.review_cases?.title ?? "-",
      requirementId: row.requirements?.req_code ?? "-", kind: row.kind as HistoryEntry["kind"], summary: summary(row),
      aiVerdict: row.verdicts ? AI_LABEL[row.verdicts.verdict as Verdict] ?? row.verdicts.verdict : undefined,
      by: row.profiles?.display_name || "-", note: row.note ?? undefined,
    }))
    .reverse();
}
