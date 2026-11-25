import type { Role } from "./types";

// 화면 뼈대용 예시 데이터다. 실제 구성원, 시험 기준, 확정 기록이 아니다(합성).
export interface Member {
  id: string;
  name: string;
  email: string;
  role: Role;
  status: "active" | "invited" | "inactive";
}

export const mockMembers: Member[] = [
  { id: "m1", name: "연구원 예시 1", email: "researcher1@example.com", role: "researcher", status: "active" },
  { id: "m2", name: "연구원 예시 2", email: "researcher2@example.com", role: "researcher", status: "active" },
  { id: "m3", name: "관리자 예시", email: "admin@example.com", role: "admin", status: "active" },
  { id: "m4", name: "(초대 대기)", email: "new.member@example.com", role: "researcher", status: "invited" },
];

export type EvidenceLevel = "confirmed" | "researched" | "assumed";

export interface CriteriaRow {
  id: string;
  partGroup: string;
  standard: string;
  conditionKey: string;
  range: string;
  unit: string;
  source: string;
  level: EvidenceLevel;
  version: string;
}

export const LEVEL_LABEL: Record<EvidenceLevel, string> = {
  confirmed: "확인",
  researched: "조사",
  assumed: "가정",
};

// 판정 기준표 1차 초안과는 별개의 예시 값이다. 실제 값은 정현이 시드로 넣는다.
export const mockCriteria: CriteriaRow[] = [
  { id: "c1", partGroup: "EV 릴레이", standard: "제조사 카탈로그", conditionKey: "절연저항", range: "≥ 1,000", unit: "MΩ (500 VDC)", source: "카탈로그(예시)", level: "confirmed", version: "v0.1" },
  { id: "c2", partGroup: "EV 릴레이", standard: "제조사 카탈로그", conditionKey: "내전압", range: "2,500", unit: "Vrms, 1분", source: "카탈로그(예시)", level: "confirmed", version: "v0.1" },
  { id: "c3", partGroup: "EV 릴레이", standard: "ISO 16750-4", conditionKey: "동작 온도", range: "-40 ~ +85", unit: "℃", source: "규격 미리보기(예시)", level: "confirmed", version: "v0.1" },
  { id: "c4", partGroup: "전장 공통", standard: "ISO 16750-2", conditionKey: "과전압", range: "18", unit: "V, 60분", source: "규격 미리보기(예시)", level: "confirmed", version: "v0.1" },
  { id: "c5", partGroup: "EV 릴레이", standard: "ISO 16750-3", conditionKey: "진동", range: "10 ~ 1,000", unit: "Hz, 1.0 G, 축당 8 h", source: "검색 요약(예시)", level: "researched", version: "v0.1" },
  { id: "c6", partGroup: "EV 릴레이", standard: "IEC 61810-1", conditionKey: "기계 수명", range: "≥ 200,000", unit: "회", source: "목록만 확인(예시)", level: "researched", version: "v0.1" },
  { id: "c7", partGroup: "EV 릴레이", standard: "제조사 카탈로그", conditionKey: "차단 용량", range: "400 / 450", unit: "A / VDC, 1회", source: "카탈로그(예시)", level: "confirmed", version: "v0.1" },
  { id: "c8", partGroup: "전장 공통", standard: "ISO 16750-4", conditionKey: "염수 분무", range: "96", unit: "h", source: "가정", level: "assumed", version: "v0.1" },
  { id: "c9", partGroup: "전장 공통", standard: "고객 요구", conditionKey: "시료 수", range: "≥ 6", unit: "개", source: "가정", level: "assumed", version: "v0.1" },
];

export interface HistoryEntry {
  id: number;
  at: string;
  caseTitle: string;
  requirementId: string;
  kind: "verdict_confirmed" | "reuse_recorded" | "reopened";
  summary: string;
  aiVerdict?: string;
  by: string;
  note?: string;
}

export const mockHistory: HistoryEntry[] = [
  { id: 6, at: "2026-11-24 17:20", caseTitle: "고객 B 전류 차단 요구", requirementId: "R-4", kind: "reopened", summary: "다시 검토 열기", by: "연구원 예시 1", note: "고객 사양 Rev.D로 변경" },
  { id: 5, at: "2026-11-24 16:05", caseTitle: "고객 B 전류 차단 요구", requirementId: "R-4", kind: "reuse_recorded", summary: "재사용 인정: 고객 협의 중", by: "연구원 예시 1" },
  { id: 4, at: "2026-11-24 15:48", caseTitle: "고객 B 전류 차단 요구", requirementId: "R-4", kind: "verdict_confirmed", summary: "판정 확정: 부분 검증 (기준값 미달)", aiVerdict: "충족", by: "연구원 예시 1", note: "전압 16 V만 시험됨" },
  { id: 3, at: "2026-11-23 11:30", caseTitle: "프리차지 릴레이 신규 사양", requirementId: "R-2", kind: "verdict_confirmed", summary: "판정 확정: 누락", aiVerdict: "확인 필요", by: "연구원 예시 2" },
  { id: 2, at: "2026-11-22 14:10", caseTitle: "프리차지 릴레이 신규 사양", requirementId: "R-1", kind: "verdict_confirmed", summary: "판정 확정: 충족 (일괄)", aiVerdict: "충족", by: "연구원 예시 2" },
  { id: 1, at: "2026-11-20 10:02", caseTitle: "와이퍼 모터 개조 요구", requirementId: "R-1", kind: "verdict_confirmed", summary: "판정 확정: 충족 (일괄)", aiVerdict: "충족", by: "연구원 예시 1" },
];
