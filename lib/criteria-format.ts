import type { CriteriaRow, PartFamily } from "./mock-admin";

export const PART_FAMILY_LABEL: Record<PartFamily, string> = {
  ev_relay: "EV 릴레이",
  common: "공통",
  wiper_motor: "와이퍼 모터",
};

// 시드 조건 키 코드 → 화면 글자(코드는 작게 함께 보여 준다)
// 이름은 판정 기준서 4-1절 키 표·정답셋-모양 4.1절과 같게 쓴다. 아래 옛 이름(voltage 등)은 예전 시드·예시 데이터용으로 남겨 둔다.
export const CONDITION_KEY_LABEL: Record<string, string> = {
  temperature: "온도",
  humidity: "습도",
  supply_voltage: "공급 전압",
  coil_voltage: "코일 전압",
  applied_voltage: "인가 전압",
  current: "전류",
  duration: "시간",
  cycles: "사이클 수",
  operations: "개폐 횟수",
  sample_size: "시료 수",
  acceleration: "가속도",
  frequency: "주파수",
  pulse_duration: "펄스 폭",
  field_strength: "전계 강도",
  insulation_resistance: "절연저항",
  leakage_current: "누설전류",
  contact_voltage_drop: "접점 전압 강하",
  pickup_voltage: "동작 전압",
  operate_time: "동작 시간",
  release_time: "복귀 시간",
  noise: "소음",
  axes_count: "축 수",
  transient_emission_voltage: "과도 방출 전압",
  voltage: "전압",
  dielectric_voltage: "내전압",
  vibration_freq: "진동 주파수",
  vibration_accel: "진동 가속도",
};

const UNIT_LABEL: Record<string, string> = {
  degC: "℃",
  MOhm: "MΩ",
  count: "회",
  min: "분",
  h: "시간",
  V: "V",
  A: "A",
  ms: "ms",
  s: "초",
  mA: "mA",
  pctRH: "%RH",
  m_s2: "m/s²",
  "V/m": "V/m",
  V_m: "V/m", // 시드 v0.3의 전계 강도 단위 코드
  dBA: "dB(A)",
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
