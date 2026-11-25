// 화면의 요구사항 추가·고치기·제외 → requirements 변경. 규칙은 0002 마이그레이션 guard_requirement_update와 RLS를 따른다:
// 연구원이 넣는 행은 origin = manual, 고치기는 원본을 가리키는 새 행(supersedes_id), 기존 행은 제외 표시만 바꾼다.
import { nextRequirementId, type CaseAction, type CaseState } from "../case-state.ts";
import type { RowRefs } from "./confirmation-rows.ts";

export type RequirementChange =
  | { kind: "insert"; code: string; row: Record<string, unknown> }
  | { kind: "update"; id: string; patch: { excluded_at: string | null; excluded_by: string | null } }
  | null;

type Who = { userId: string; caseId: string; now: string };

function manualRow(text: string, code: string, who: Who): Record<string, unknown> {
  const trimmed = text.trim();
  if (!trimmed) throw new Error("요구사항 글이 비어 있어요. 내용을 적고 다시 저장해 주세요.");
  return { case_id: who.caseId, origin: "manual", req_code: code, text_original: trimmed, created_by: who.userId };
}

// 번호는 화면 상태(caseReducer)와 같은 규칙으로 정해 저장 뒤 화면과 DB 번호가 같다. now는 바깥에서 넣는다.
export function requirementChange(action: CaseAction, state: CaseState, refs: RowRefs, who: Who): RequirementChange {
  if (action.type === "add_requirement") {
    const code = nextRequirementId(state.requirements, "R-");
    return { kind: "insert", code, row: manualRow(action.text, code, who) };
  }
  if (action.type === "edit_requirement") {
    const original = refs[action.requirementId];
    if (!original) return null;
    const code = nextRequirementId(state.requirements, "R-");
    return { kind: "insert", code, row: { ...manualRow(action.text, code, who), supersedes_id: original.requirementId } };
  }
  if (action.type === "toggle_exclude") {
    const current = state.requirements.find((r) => r.id === action.requirementId);
    const ref = refs[action.requirementId];
    if (!current || !ref) return null;
    const patch = current.excluded ? { excluded_at: null, excluded_by: null } : { excluded_at: who.now, excluded_by: who.userId };
    return { kind: "update", id: ref.requirementId, patch };
  }
  return null;
}
