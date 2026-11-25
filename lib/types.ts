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
export type BulkExcludeReason =
  | "low_match_confidence"
  | "multi_row_merge"
  | "edition_value_compare"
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

export interface MissingCondition {
  label: string; // 사람 말로 적은 빠진 조건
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
  bulkExclude: BulkExcludeReason[];
  requirementEvidence: Evidence;
  testEvidence?: Evidence;
  note?: string;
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
