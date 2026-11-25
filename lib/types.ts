// 판정 값은 docs/판정결과-모양.md(PR #6)의 코드 값과 같게 쓴다.
export type Verdict = "satisfied" | "partial" | "missing" | "needs_review";

// 검토 건 종류: same_project = (가) 같은 프로젝트, carry_over = (나) 기존 결과 재사용
export type CaseKind = "same_project" | "carry_over";

export type Role = "researcher" | "admin";

export type VerdictCounts = Record<Verdict, number>;

export interface ReviewCase {
  id: string;
  title: string;
  kind: CaseKind;
  baseProduct?: string; // (나)만
  counts: VerdictCounts; // 현재 판정 기준(확정 값이 있으면 확정, 없으면 AI·규칙 판정)
  confirmed: number; // 확정 이력이 있는 요구사항 수
  updatedAt: string; // YYYY-MM-DD
}

export interface WeeklyConfirmed {
  label: string;
  confirmed: number;
}

// ---- 검토 건 상세(2단계) ----
export type PartialReason = "condition_subset" | "below_criteria" | "method_mismatch" | "insufficient_samples";
export type ReviewReason =
  | "unreadable"
  | "value_missing"
  | "unit_unconvertible"
  | "edition_incomparable"
  | "low_match_confidence"
  | "method_unspecified";
export type Reason = PartialReason | ReviewReason;

// 일괄 확정에서 빼는 이유(한솔 결정 D-3)
// 코드 이름은 엔진 판정 API의 bulk_exclude_reasons와 같다. ReviewReason의 low_match_confidence와는 다른 값이다.
export type BulkExcludeReason =
  | "confidence_below_threshold"
  | "combined_rows"
  | "edition_value_compared"
  | "manual_requirement";

// 확정 판정은 3종이다(확인 필요는 연구원이 셋 중 하나로 정해 확정한다).
export type ConfirmedVerdict = "satisfied" | "partial" | "missing";
export type ReuseAcceptance = "accepted" | "rejected" | "negotiating";

export interface Evidence {
  doc: string;
  where: string; // 쪽·절·행·셀 위치
  quote: string;
  marks: string[]; // quote 안에서 굵게 보일 비교 조건 문구
}

// 빠진 조건: 엔진 판정 API(missing_conditions)와 같은 모양이다. 화면 글자는 formatMissingCondition이 만든다.
// 범위형은 시험하지 않은 구간이고(min~max, 경계 포함 여부 함께), 목록형은 빠진 항목 이름이다.
export interface MissingRange {
  key: string;
  min?: number;
  min_inclusive?: boolean;
  max?: number;
  max_inclusive?: boolean;
  unit?: string | null;
}
export interface MissingList {
  key: string;
  missing_items: string[];
}
export type MissingCondition = MissingRange | MissingList;

// 채점용 짝 후보(엔진 candidates). 화면에는 보이지 않는다.
export interface MatchCandidate {
  test_item_id: string;
  confidence: number;
}

// 시험 근거는 짝 시험 행마다 하나씩이다. 행마다 시험 번호, 합·불, 덮은 조건을 따로 보인다(엔진 matches 순서와 같게).
export interface TestEvidence extends Evidence {
  testId: string;
  result: "pass" | "fail" | "not_recorded";
  covers?: string; // 이 행이 덮은 조건 한 줄(예: "+85 ℃ 구간")
}

// 조건 하나의 충족 여부. 판정은 이 목록이 아니라 규칙(코드)이 내고, 화면은 보여 주기만 한다.
export interface ConditionCheck {
  label: string;
  met: boolean;
  note?: string;
}

export interface Requirement {
  id: string;
  text: string;
  origin: "ai" | "manual";
  excluded: boolean;
  verdict: Verdict; // AI·규칙 판정(원본)
  reasons: Reason[];
  missing: MissingCondition[];
  matchConfidence: number; // 0~1
  bulkExclude: BulkExcludeReason[]; // 엔진 bulk_exclude_reasons. 비어 있는 충족만 일괄 확정 대상
  usedTestItemIds?: string[]; // 엔진 used_test_item_ids: 판정에 쓴 시험 항목
  engineNotes?: string[]; // 엔진 notes: 판단하지 못한 조건 메모(예: unit_unconvertible)
  candidates?: MatchCandidate[]; // 엔진 candidates: 채점용, 화면에 그리지 않는다
  conditions?: ConditionCheck[]; // 요구의 조건을 하나씩 확인한 결과(레퍼런스: Docsie 조건별 확인)
  requirementEvidence: Evidence;
  testEvidence?: TestEvidence[];
  note?: string;
  explanation?: string; // ERD verdicts.explanation: 판정 설명 한두 문장(분석 단계에서 붙음)
  risk?: string; // ERD verdicts.risk: 이대로 두면 생기는 위험 한 줄
  supersedes?: string; // 연구원이 고친 수정본이 가리키는 원본 요구사항 id
}

export type ConfirmationKind = "verdict_confirmed" | "reuse_recorded" | "reopened";

export interface Confirmation {
  id: number;
  requirementId: string;
  kind: ConfirmationKind;
  verdict?: ConfirmedVerdict;
  reasons?: Reason[];
  missing?: MissingCondition[];
  reuse?: ReuseAcceptance;
  mode?: "single" | "bulk";
  note?: string;
  at: string; // YYYY-MM-DD HH:mm
}
