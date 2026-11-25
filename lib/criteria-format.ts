import type { CriteriaRow, PartFamily } from "./mock-admin";

export const PART_FAMILY_LABEL: Record<PartFamily, string> = {
  ev_relay: "EV 릴레이",
  common: "공통",
  wiper_motor: "와이퍼 모터",
};

// 시드 조건 키 코드 → 화면 글자(코드는 작게 함께 보여 준다)
export const CONDITION_KEY_LABEL: Record<string, string> = {
  temperature: "온도",
  voltage: "전압",
  current: "전류",
  duration: "시간",
  operations: "횟수",
  insulation_resistance: "절연저항",
  dielectric_voltage: "내전압",
  leakage_current: "누설전류",
  vibration_freq: "진동 주파수",
  vibration_accel: "진동 가속도",
};

const UNIT_LABEL: Record<string, string> = {
  degC: "℃",
  MOhm: "MΩ",
  count: "회",
  min: "분",
  h: "시간",
};

export function unitLabel(unit: string): string {
  return UNIT_LABEL[unit] ?? unit;
}

function num(value: number): string {
  return value.toLocaleString("ko-KR");
}

// 기준값을 범위(경계 포함 여부)나 단일 값으로 적는다. 예: ≥ 100, 10 ~ 1,000, -40 ~ 85
export function formatCriteriaRange(row: CriteriaRow): string {
  const { min, max, value } = row;
  if (min !== undefined && max !== undefined) {
    const from = row.minInclusive ? num(min) : `> ${num(min)}`;
    const to = row.maxInclusive ? num(max) : `< ${num(max)}`;
    return `${from} ~ ${to}`;
  }
  if (min !== undefined) return `${row.minInclusive ? "≥" : ">"} ${num(min)}`;
  if (max !== undefined) return `${row.maxInclusive ? "≤" : "<"} ${num(max)}`;
  return value === undefined ? "-" : num(value);
}

export function sourceHost(url: string): string {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
}
