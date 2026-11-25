"""결과물에 쓰는 한국어 표기(용어집·IA 이유 칩과 같은 말). 판정·이유·재사용 인정·조건을 사람이 읽는 글로 바꾼다."""

from datetime import datetime, timedelta, timezone

from engine.domain.units import AT_LEAST, AT_MOST, comparison_mode

_KST = timezone(timedelta(hours=9))

VERDICT = {"satisfied": "충족", "partial": "부분 검증", "missing": "누락", "needs_review": "확인 필요", "not_judged": "판정 없음"}
REASON = {
    "condition_subset": "조건 일부", "below_criteria": "기준값 미달", "method_mismatch": "검증 방법 불일치",
    "insufficient_samples": "표본 수 부족", "unreadable": "읽지 못함", "value_missing": "값 없음",
    "unit_unconvertible": "단위 변환 불가", "edition_incomparable": "규격판 다름", "low_match_confidence": "짝 확신도 낮음",
    "method_unspecified": "검증 방법 미정",
}
REUSE = {"accepted": "인정", "rejected": "불인정", "negotiating": "고객 협의 중", "unrecorded": "미입력"}
CATEGORY = {"electrical": "전기", "performance": "성능", "durability_env": "내구·환경", "mechanical": "기구", "certification": "인증"}
CONDITION = {
    "temperature": "온도", "duration": "유지 시간", "cycles": "사이클", "operations": "개폐 횟수", "sample_size": "시료 수",
    "supply_voltage": "공급 전압", "applied_voltage": "인가 전압", "insulation_resistance": "절연저항", "current": "전류",
    "leakage_current": "누설전류", "acceleration": "가속도", "frequency": "주파수", "pulse_duration": "펄스 시간",
    "axes": "축·방향", "humidity": "상대습도", "coil_voltage": "코일 전압", "pickup_voltage": "동작 전압",
    "contact_voltage_drop": "접점 전압강하", "operate_time": "동작 시간", "release_time": "복귀 시간", "ip_code": "방진·방수 등급",
    "chemicals": "내약품 시약", "operating_mode": "작동 상태", "noise": "소음", "field_strength": "전계 세기",
    "circuits": "회로 쌍", "verification_method": "검증 방법", "standard": "규격",
}
UNIT = {"degC": "℃", "pctRH": "%RH", "count": "회", "MOhm": "MΩ", "m_s2": "m/s²"}


def condition_text(condition: dict) -> str:
    """{"key", "min", "max", "unit", "items", "value"} → "온도 -40 ~ -30 ℃". 경계 포함 여부는 괄호로 표시한다."""
    label = CONDITION.get(condition.get("key"), condition.get("key"))
    items = condition.get("items") or condition.get("missing_items")
    if items:
        return f"{label} {', '.join(items)}"
    unit = UNIT.get(condition.get("unit") or "", condition.get("unit") or "")
    low, high = condition.get("min"), condition.get("max")
    if low is None and high is None:
        return f"{label} {condition.get('value')}" if condition.get("value") else label
    if low is None or high is None or low == high:
        value = low if low is not None else high
        # "이상·이하"는 비교 방향이 그런 키(합격 기준·최소 요구)에만 붙인다. 시험에 거는 값(인가 전압 등)은 값만 적는다.
        mode = comparison_mode(condition.get("key") or "")
        sign = "이상" if high is None and mode == AT_LEAST else "이하" if low is None and mode == AT_MOST else ""
        return f"{label} {_number(value)} {unit} {sign}".strip()
    left = "[" if condition.get("min_inclusive", True) else "("
    right = "]" if condition.get("max_inclusive", True) else ")"
    return f"{label} {left}{_number(low)} ~ {_number(high)}{right} {unit}".strip()


def source_text(source: dict) -> str:
    parts = [source.get("document_id")]
    if source.get("section"):
        parts.append(f"{source['section']}절")
    if source.get("sheet"):
        parts.append(f"{source['sheet']} 시트")
    if source.get("row"):
        parts.append(f"{source['row']}행")
    if source.get("version"):
        parts.append(source["version"])
    return " ".join(str(p) for p in parts if p)


def _number(value) -> str:
    return f"{value:g}" if isinstance(value, (int, float)) else str(value)


def time_text(value: str | None) -> str | None:
    """DB 시각(ISO, UTC) → 한국 시간 "YYYY-MM-DD HH:MM"."""
    if not value:
        return None
    return datetime.fromisoformat(value).astimezone(_KST).strftime("%Y-%m-%d %H:%M")
