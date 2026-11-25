import type { ReviewCase, Verdict, VerdictCounts, WeeklyConfirmed } from "./types";

// 화면 뼈대용 예시 데이터다. 실제 시험 결과나 고객 자료가 아니다(합성, 이름도 가상).
export const mockCases: ReviewCase[] = [
  {
    id: "rc-001",
    title: "고객 A 신규 요구 (1,000 V급)",
    kind: "carry_over",
    baseProduct: "EVR-M100 (1,000 V / 100 A급, 가상)",
    counts: { satisfied: 4, partial: 5, missing: 1, needs_review: 2 },
    confirmed: 0,
    updatedAt: "2026-11-25",
  },
  {
    id: "rc-002",
    title: "고객 B 전류 차단 요구",
    kind: "carry_over",
    baseProduct: "EVR-M100 (1,000 V / 100 A급, 가상)",
    counts: { satisfied: 14, partial: 4, missing: 2, needs_review: 3 },
    confirmed: 23,
    updatedAt: "2026-11-24",
  },
  {
    id: "rc-003",
    title: "예시 릴레이 시험 계획 대조",
    kind: "same_project",
    counts: { satisfied: 20, partial: 3, missing: 1, needs_review: 1 },
    confirmed: 0,
    updatedAt: "2026-11-23",
  },
  {
    id: "rc-004",
    title: "프리차지 릴레이 신규 사양",
    kind: "carry_over",
    baseProduct: "예시 릴레이 200 A",
    counts: { satisfied: 9, partial: 6, missing: 5, needs_review: 4 },
    confirmed: 6,
    updatedAt: "2026-11-22",
  },
  {
    id: "rc-005",
    title: "와이퍼 모터 개조 요구",
    kind: "same_project",
    counts: { satisfied: 11, partial: 2, missing: 2, needs_review: 0 },
    confirmed: 15,
    updatedAt: "2026-11-20",
  },
];

export const mockWeekly: WeeklyConfirmed[] = [
  { label: "10/20", confirmed: 3 },
  { label: "10/27", confirmed: 7 },
  { label: "11/3", confirmed: 5 },
  { label: "11/10", confirmed: 11 },
  { label: "11/17", confirmed: 9 },
  { label: "11/24", confirmed: 14 },
];

export const VERDICT_ORDER: Verdict[] = ["satisfied", "partial", "missing", "needs_review"];

export function totalOf(counts: VerdictCounts): number {
  return VERDICT_ORDER.reduce((sum, key) => sum + counts[key], 0);
}

export function sumCounts(cases: ReviewCase[]): VerdictCounts {
  const total: VerdictCounts = { satisfied: 0, partial: 0, missing: 0, needs_review: 0 };
  for (const item of cases) {
    for (const key of VERDICT_ORDER) total[key] += item.counts[key];
  }
  return total;
}

export function getCase(id: string): ReviewCase | undefined {
  return mockCases.find((item) => item.id === id);
}
