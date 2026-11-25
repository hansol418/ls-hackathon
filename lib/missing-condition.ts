import type { MissingCondition, MissingList, MissingRange } from "./types";

// 엔진 missing_conditions를 화면 글자로 바꾼다. 예: 15회 초과~30회 미검증, X·Y축 미검증.
const UNIT_LABEL: Record<string, string> = {
  degC: "℃",
  V: "V",
  A: "A",
  min: "분",
  h: "시간",
  Hz: "Hz",
  ms: "ms",
};

// count는 무엇을 세는지에 따라 단위 글자가 다르다.
const COUNT_UNIT_BY_KEY: Record<string, string> = {
  cycles: "회",
  operations: "회",
  sample_size: "개",
  axes_count: "개",
};

// 단위만으로 무엇인지 알기 어려운 키만 앞에 이름을 붙인다.
const KEY_PREFIX: Record<string, string> = {
  temperature: "온도 ",
  voltage: "전압 ",
  current: "전류 ",
  duration: "시간 ",
  sample_size: "시료 ",
};

export function isMissingList(condition: MissingCondition): condition is MissingList {
  return "missing_items" in condition;
}

function unitText(condition: MissingRange): string {
  if (!condition.unit) return "";
  if (condition.unit === "count") return COUNT_UNIT_BY_KEY[condition.key] ?? "";
  return UNIT_LABEL[condition.unit] ?? ` ${condition.unit}`;
}

function valueText(value: number, unit: string): string {
  const number = value.toLocaleString("ko-KR");
  return unit === "℃" || unit === "V" || unit === "A" || unit === "ms" || unit === "Hz" ? `${number} ${unit}` : `${number}${unit}`;
}

function formatRange(condition: MissingRange): string {
  const { min, max } = condition;
  const unit = unitText(condition);
  const prefix = KEY_PREFIX[condition.key] ?? "";
  const lo = min === undefined ? undefined : valueText(min, unit);
  const hi = max === undefined ? undefined : valueText(max, unit);
  if (lo && hi) {
    const from = condition.min_inclusive ? lo : `${lo} 초과`;
    const to = condition.max_inclusive ? hi : `${hi} 미만`;
    return `${prefix}${from}~${to} 미검증`;
  }
  if (lo) return `${prefix}${lo} ${condition.min_inclusive ? "이상" : "초과"} 미검증`;
  if (hi) return `${prefix}${hi} ${condition.max_inclusive ? "이하" : "미만"} 미검증`;
  return `${prefix.trim() || condition.key} 미검증`;
}

export function formatMissingCondition(condition: MissingCondition): string {
  if (isMissingList(condition)) {
    const items = condition.missing_items.join("·");
    // 연구원이 직접 적은 빠진 조건은 글자 그대로 보여 준다.
    if (condition.key === CUSTOM_KEY) return items;
    return condition.key === "axes" ? `${items}축 미검증` : `${items} 미검증`;
  }
  return formatRange(condition);
}

// 연구원이 확정 창에서 직접 적은 빠진 조건에 쓰는 키(목록형 한 칸).
export const CUSTOM_KEY = "custom";

export function customMissing(text: string): MissingCondition {
  return { key: CUSTOM_KEY, missing_items: [text] };
}
