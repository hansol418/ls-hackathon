// 화면의 확정 동작 → confirmations에 넣을 행. 종류마다 채우는 칸은 ERD 4절·0003 마이그레이션의 check와 같다.
import type { CaseAction } from "../case-state.ts";

export type RowRefs = Record<string, { requirementId: string; verdictId: string | null }>;
type Row = Record<string, unknown>;

function verdictRow(refs: RowRefs, code: string): { requirement_id: string; verdict_id: string } {
  const ref = refs[code];
  if (!ref?.verdictId) throw new Error(`${code}에는 판정 행이 없어 확정할 수 없어요. 분석이 끝난 뒤 다시 확정해 주세요.`);
  return { requirement_id: ref.requirementId, verdict_id: ref.verdictId };
}

export function confirmationRows(action: CaseAction, refs: RowRefs, userId: string): Row[] {
  switch (action.type) {
    case "confirm_single":
      return [{ ...verdictRow(refs, action.requirementId), kind: "verdict_confirmed", confirmed_verdict: action.verdict,
        confirmed_reasons: action.reasons, confirmed_missing_conditions: action.missing, confirm_mode: "single",
        note: action.note.trim() || null, confirmed_by: userId }];
    case "confirm_bulk":
      return action.requirementIds.filter((code) => refs[code]?.verdictId).map((code) => ({
        ...verdictRow(refs, code), kind: "verdict_confirmed", confirmed_verdict: "satisfied", confirmed_reasons: [],
        confirmed_missing_conditions: [], confirm_mode: "bulk", note: null, confirmed_by: userId }));
    case "record_reuse":
      return refs[action.requirementId]
        ? [{ requirement_id: refs[action.requirementId].requirementId, kind: "reuse_recorded", reuse_acceptance: action.reuse, confirmed_by: userId }]
        : [];
    case "reopen":
      return refs[action.requirementId]
        ? [{ requirement_id: refs[action.requirementId].requirementId, kind: "reopened", note: action.note, confirmed_by: userId }]
        : [];
    default:
      return []; // 요구 추가·고치기·제외는 시연판에서 저장하지 않는다(Spec-demo-connect 5절)
  }
}
