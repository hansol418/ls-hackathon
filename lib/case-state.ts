import type {
  BulkExcludeReason,
  Confirmation,
  ConfirmedVerdict,
  MissingCondition,
  Reason,
  Requirement,
  ReuseAcceptance,
  Verdict,
} from "./types";

export const REASON_LABEL: Record<Reason, string> = {
  condition_subset: "조건 일부",
  below_criteria: "기준값 미달",
  method_mismatch: "검증 방법 불일치",
  insufficient_samples: "표본 수 부족",
  unreadable: "읽지 못함",
  value_missing: "값 없음",
  unit_unconvertible: "단위 변환 불가",
  edition_incomparable: "규격판 다름",
  low_match_confidence: "짝 확신도 낮음",
  method_unspecified: "검증 방법 미정",
};

export const PARTIAL_REASONS: Reason[] = [
  "condition_subset",
  "below_criteria",
  "method_mismatch",
  "insufficient_samples",
];

export const BULK_EXCLUDE_LABEL: Record<BulkExcludeReason, string> = {
  confidence_below_threshold: "짝 확신도 0.8 미만",
  combined_rows: "시험 여러 행을 합쳐 충족",
  edition_value_compared: "규격판이 달라 값 비교로 충족",
  manual_requirement: "연구원이 추가한 요구",
};

export const REUSE_LABEL: Record<ReuseAcceptance | "not_entered", string> = {
  accepted: "인정",
  rejected: "불인정",
  negotiating: "고객 협의 중",
  not_entered: "미입력",
};

export const CONFIRMED_LABEL: Record<ConfirmedVerdict, string> = {
  satisfied: "충족",
  partial: "부분 검증",
  missing: "누락",
};

// 확정 이력은 추가만 한다(지우거나 고치지 않는다). 현재 판정 등은 이 기록에서 계산한다.
export interface CaseState {
  requirements: Requirement[];
  confirmations: Confirmation[];
  // 다시 분석한 시점의 확정 이력 개수. 이 번호 앞의 재사용 인정 기록은 현재 값으로 치지 않는다(이력은 남는다).
  reuseResetAt?: number;
}

export type CaseAction =
  | {
      type: "confirm_single";
      requirementId: string;
      verdict: ConfirmedVerdict;
      reasons: Reason[];
      missing: MissingCondition[];
      note: string;
      at: string;
    }
  | { type: "confirm_bulk"; requirementIds: string[]; at: string }
  | { type: "record_reuse"; requirementId: string; reuse: ReuseAcceptance; at: string }
  | { type: "reopen"; requirementId: string; note: string; at: string }
  | { type: "add_requirement"; text: string }
  | { type: "edit_requirement"; requirementId: string; text: string }
  | { type: "toggle_exclude"; requirementId: string }
  | { type: "reanalyze" };

function append(state: CaseState, entry: Omit<Confirmation, "id">): CaseState {
  return {
    ...state,
    confirmations: [...state.confirmations, { ...entry, id: state.confirmations.length + 1 }],
  };
}

// 다음 요구 번호. 엔진이 만든 번호가 세 자리(R-001)면 같은 자리수로 맞춘다(예시 데이터는 R-1 모양).
export function nextRequirementId(requirements: Requirement[], prefix: string): string {
  const used = new Set(requirements.map((item) => item.id));
  const width = requirements.some((item) => /^\D*-0\d/.test(item.id)) ? 3 : 0;
  const code = (index: number) => `${prefix}${String(index).padStart(width, "0")}`;
  let index = requirements.length + 1;
  while (used.has(code(index))) index += 1;
  return code(index);
}

export function caseReducer(state: CaseState, action: CaseAction): CaseState {
  switch (action.type) {
    case "confirm_single":
      return append(state, {
        requirementId: action.requirementId,
        kind: "verdict_confirmed",
        verdict: action.verdict,
        reasons: action.reasons,
        missing: action.missing,
        mode: "single",
        note: action.note,
        at: action.at,
      });
    case "confirm_bulk":
      return action.requirementIds.reduce<CaseState>((acc, id) => {
        const req = acc.requirements.find((item) => item.id === id);
        if (!req || req.verdict !== "satisfied") return acc;
        return append(acc, {
          requirementId: id,
          kind: "verdict_confirmed",
          verdict: "satisfied",
          reasons: [],
          missing: [],
          mode: "bulk",
          at: action.at,
        });
      }, state);
    case "record_reuse":
      return append(state, {
        requirementId: action.requirementId,
        kind: "reuse_recorded",
        reuse: action.reuse,
        at: action.at,
      });
    case "reanalyze":
      return { ...state, reuseResetAt: state.confirmations.length };
    case "reopen":
      return append(state, {
        requirementId: action.requirementId,
        kind: "reopened",
        note: action.note,
        at: action.at,
      });
    case "add_requirement": {
      const id = nextRequirementId(state.requirements, "R-");
      const added: Requirement = {
        id,
        text: action.text,
        origin: "manual",
        excluded: false,
        verdict: "needs_review",
        reasons: ["method_unspecified"],
        missing: [],
        matchConfidence: 0,
        bulkExclude: ["manual_requirement"],
        requirementEvidence: { doc: "연구원이 직접 추가", where: "-", quote: action.text, marks: [] },
        note: "다시 분석을 누르면 이 요구사항도 대조해요.",
      };
      return { ...state, requirements: [...state.requirements, added] };
    }
    case "edit_requirement": {
      // 원본은 지우지 않고 제외 표시한 뒤 수정본을 새 행으로 둔다(ERD: 수정본은 새 행).
      const original = state.requirements.find((item) => item.id === action.requirementId);
      if (!original) return state;
      const id = nextRequirementId(state.requirements, "R-");
      const edited: Requirement = {
        ...original,
        id,
        text: action.text,
        origin: "manual",
        excluded: false,
        bulkExclude: ["manual_requirement"],
        supersedes: original.id,
      };
      return {
        ...state,
        requirements: [
          ...state.requirements.map((item) => (item.id === original.id ? { ...item, excluded: true } : item)),
          edited,
        ],
      };
    }
    case "toggle_exclude":
      return {
        ...state,
        requirements: state.requirements.map((item) =>
          item.id === action.requirementId ? { ...item, excluded: !item.excluded } : item,
        ),
      };
  }
}

// 요구사항의 확정 판정. 다시 검토 열기 뒤에는 새로 확정하기 전까지 없는 것으로 본다.
export function confirmedVerdictOf(state: CaseState, requirementId: string): ConfirmedVerdict | undefined {
  let result: ConfirmedVerdict | undefined;
  for (const entry of state.confirmations) {
    if (entry.requirementId !== requirementId) continue;
    if (entry.kind === "verdict_confirmed") result = entry.verdict;
    if (entry.kind === "reopened") result = undefined;
  }
  return result;
}

export function reuseOf(state: CaseState, requirementId: string): ReuseAcceptance | undefined {
  let result: ReuseAcceptance | undefined;
  const from = state.reuseResetAt ?? 0;
  state.confirmations.forEach((entry, index) => {
    if (index >= from && entry.requirementId === requirementId && entry.kind === "reuse_recorded") result = entry.reuse;
  });
  return result;
}

// "현재 판정": 확정 값이 있으면 확정 값, 없으면 AI·규칙 판정(ERD 6절).
export function currentVerdictOf(state: CaseState, req: Requirement): Verdict {
  return confirmedVerdictOf(state, req.id) ?? req.verdict;
}

// 재사용 인정은 (나) 검토 건에서, 판정 확정(충족·부분 검증) 뒤에만 적는다.
export function canRecordReuse(confirmed: ConfirmedVerdict | undefined): boolean {
  return confirmed === "satisfied" || confirmed === "partial";
}

// 일괄 확정 대상: 아직 확정 전이고, AI 판정이 충족이며, 약한 근거 이유가 하나도 없는 요구사항.
export function isBulkEligible(state: CaseState, req: Requirement): boolean {
  return (
    !req.excluded &&
    req.verdict === "satisfied" &&
    req.bulkExclude.length === 0 &&
    confirmedVerdictOf(state, req.id) === undefined
  );
}

export function activeRequirements(state: CaseState): Requirement[] {
  return state.requirements.filter((item) => !item.excluded);
}
