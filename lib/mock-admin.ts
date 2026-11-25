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

// 판정 기준표 화면용 행. 값은 정현의 시드(PR #13, judgement_criteria_seed_v0.3.csv(PR #29), GER-M100ST 열)를 그대로 옮겼다.
export type PartFamily = "ev_relay" | "common" | "wiper_motor";

export interface CriteriaRow {
  id: string;
  partFamily: PartFamily;
  standard: string;
  clause: string; // 같은 시험의 조건들은 같은 조항으로 묶인다
  conditionKey: string; // 조건 키 코드(temperature, voltage 등)
  min?: number;
  minInclusive?: boolean;
  max?: number;
  maxInclusive?: boolean;
  value?: number;
  unit: string; // 시드 단위 코드(degC, V, MOhm 등)
  sourceUrl: string;
  level: EvidenceLevel;
  version: string;
}

export const LEVEL_LABEL: Record<EvidenceLevel, string> = {
  confirmed: "확인",
  researched: "조사",
  assumed: "가정",
};

const LS_CATALOG = "LS e-Mobility HV DC Relay Catalog 2024-11";
const LS_URL = "https://www.lsems.com/ko/business/ev-relay/info/download/catalog/EV_Relay_Catalog_EN_241105.pdf";
export const SEED_VERSION = "v0.3-2026-11-25";

type Range = Pick<CriteriaRow, "min" | "minInclusive" | "max" | "maxInclusive" | "value">;

function relay(id: string, clause: string, conditionKey: string, unit: string, range: Range): CriteriaRow {
  return {
    id,
    partFamily: "ev_relay",
    standard: LS_CATALOG,
    clause: `GER-M100ST: ${clause}`,
    conditionKey,
    unit,
    sourceUrl: LS_URL,
    level: "confirmed",
    version: SEED_VERSION,
    ...range,
  };
}

const INSULATION = "Insulation resistance (HV-LV, HV-HV)";
const DIELECTRIC = "Dielectric strength (HV-LV, HV-HV)";
const VIBRATION = "Vibration functional";
const LIFE = "Electrical life 50 A @800 VDC";

export const mockCriteria: CriteriaRow[] = [
  relay("c1", INSULATION, "insulation_resistance", "MOhm", { min: 100, minInclusive: true }),
  relay("c2", INSULATION, "applied_voltage", "V", { value: 1000 }),
  relay("c3", DIELECTRIC, "applied_voltage", "Vrms", { min: 3000, minInclusive: true }),
  relay("c4", DIELECTRIC, "duration", "min", { min: 1, minInclusive: true }),
  relay("c5", DIELECTRIC, "leakage_current", "mA", { value: 10 }),
  relay("c6", VIBRATION, "frequency", "Hz", { min: 10, minInclusive: true, max: 1000, maxInclusive: true }),
  relay("c7", VIBRATION, "acceleration", "g", { min: 1.0, minInclusive: true }),
  relay("c8", VIBRATION, "duration", "h", { min: 8, minInclusive: true }),
  relay("c9", LIFE, "current", "A", { value: 50 }),
  relay("c10", LIFE, "applied_voltage", "V", { value: 800 }),
  relay("c11", LIFE, "operations", "count", { min: 3000, minInclusive: true }),
  relay("c12", "Ambient operating conditions", "temperature", "degC", { min: -40, minInclusive: true, max: 85, maxInclusive: true }),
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
