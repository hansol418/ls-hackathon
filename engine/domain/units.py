"""Spec 부록 A: 조건 키별 비교 방식과 단위 환산. 같은 물리량(같은 kind)끼리만 바꾼다."""

from dataclasses import dataclass

RANGE = "range"
AT_LEAST = "at_least"
AT_MOST = "at_most"
ITEMS = "items"
CATEGORY = "category"


class UnitUnconvertible(ValueError):
    """이 조건 키에서 쓸 수 없는 단위."""


@dataclass(frozen=True)
class _Unit:
    kind: str
    factor: float


def _family(kind: str, factors: dict[str, float]) -> dict[str, _Unit]:
    return {alias: _Unit(kind, factor) for alias, factor in factors.items()}


# 셈 단위는 AI가 단어로 적기도 해서 흔한 단어를 함께 받는다(대소문자 무시는 _lookup에서).
_COUNT_WORDS = ("", "count", "회", "개", "ea", "pcs", "times", "cycle", "cycles", "operation", "operations", "ops",
                "sample", "samples", "shock", "shocks", "pieces", "units")
_COUNT = _family("count", {word: 1 for word in _COUNT_WORDS})
_VOLT = _family("dc", {"V": 1, "VDC": 1, "mV": 0.001, "kV": 1000})
_MILLISECONDS = _family("time", {"ms": 1, "s": 1000, "us": 0.001, "µs": 0.001})
_DC_VOLT = _family("dc", {"V": 1, "VDC": 1, "mV": 0.001, "kV": 1000, "kVDC": 1000})
_AC_VOLT = _family("ac_rms", {"Vrms": 1, "Vac": 1, "VAC": 1, "kVrms": 1000, "kVac": 1000})

_UNITS: dict[str, dict[str, _Unit]] = {
    "temperature": _family("temperature", {"degC": 1, "°C": 1, "℃": 1, "C": 1}),
    "duration": _family("time", {"s": 1, "sec": 1, "초": 1, "min": 60, "분": 60, "h": 3600, "hr": 3600, "시간": 3600, "d": 86400}),
    "cycles": _COUNT,
    "operations": _COUNT,
    "sample_size": _COUNT,
    "supply_voltage": _DC_VOLT,
    "applied_voltage": {**_DC_VOLT, **_AC_VOLT},
    "insulation_resistance": _family(
        "resistance", {"MΩ": 1, "MOhm": 1, "kΩ": 0.001, "kOhm": 0.001, "GΩ": 1000, "GOhm": 1000, "Ω": 1e-6, "Ohm": 1e-6}
    ),
    "current": _family("current", {"A": 1, "mA": 0.001, "kA": 1000}),
    "leakage_current": _family("current", {"mA": 1, "µA": 0.001, "uA": 0.001, "μA": 0.001, "A": 1000}),
    "acceleration": _family("acceleration", {"m/s²": 1, "m/s2": 1, "m_s2": 1, "G": 9.80665, "g": 9.80665}),
    "frequency": _family("frequency", {"Hz": 1, "kHz": 1000}),
    "pulse_duration": _MILLISECONDS,
    "noise": _family("noise", {"dB(A)": 1, "dBA": 1}),
    "field_strength": _family("field", {"V/m": 1}),
    # 정답셋 4.1절·시드에서 온 키(2026-11-25 결정 A3): 이름은 정현 것 그대로
    "humidity": _family("humidity", {"pctRH": 1, "%RH": 1, "%": 1}),
    "coil_voltage": _VOLT,
    "pickup_voltage": _VOLT,
    "contact_voltage_drop": _VOLT,
    "operate_time": _MILLISECONDS,
    "release_time": _MILLISECONDS,
}

_MODES: dict[str, str] = {
    "temperature": RANGE,
    "supply_voltage": RANGE,
    "frequency": RANGE,
    "pulse_duration": RANGE,
    "duration": AT_LEAST,
    "cycles": AT_LEAST,
    "operations": AT_LEAST,
    "applied_voltage": AT_LEAST,
    "insulation_resistance": AT_LEAST,
    "current": AT_LEAST,
    "acceleration": AT_LEAST,
    "sample_size": AT_LEAST,
    "field_strength": AT_LEAST,
    "leakage_current": AT_MOST,
    "noise": AT_MOST,
    "axes": ITEMS,
    "verification_method": CATEGORY,
    "standard": CATEGORY,
    "humidity": RANGE,
    "coil_voltage": RANGE,
    "pickup_voltage": AT_MOST,
    "contact_voltage_drop": AT_MOST,
    "operate_time": AT_MOST,
    "release_time": AT_MOST,
    "ip_code": CATEGORY,
    "chemicals": ITEMS,
    "operating_mode": CATEGORY,
    "circuits": ITEMS,  # 측정 회로 쌍(HV-LV, HV-HV). 판정 기준서 4-1절 D4(한솔 동의 2026-11-25)
}

# 판정 기준서 4-1절 R3(S10, 한솔 결정 2026-11-25): 여러 행에 나눠 덮어도 되는 것은 (가) 범위 키의 양 끝,
# (나) 목록 키의 항목, (다) 서로 다른 합격 기준뿐이다. 그 밖의 조건(전류·전압·횟수·시간 등 한 시험에 같이
# 거는 조건)은 덮는 데 쓴 행마다 스스로 덮어야 한다.
SPLIT_RANGE_KEYS = frozenset({"temperature", "humidity", "supply_voltage"})
PASS_CRITERIA_KEYS = frozenset({
    "insulation_resistance", "leakage_current", "contact_voltage_drop", "pickup_voltage",
    "operate_time", "release_time", "noise",
})
# 요구가 값 하나일 때 더 센 시험이 덮는 범위 키(R2, 한솔 결정: 온도·습도만). 공급 전압은 저전압 동작이 핵심일 수 있어 뺀다.
SINGLE_VALUE_STRESS_KEYS = frozenset({"temperature", "humidity"})
# 요구 등급을 나타내는 키. S10에서 한 행만 고를 때 이 키를 덮는 행을 먼저 고른다(정답 C-DEV-03 3.5.4와 같음).
GRADE_KEYS = ("applied_voltage", "supply_voltage", "coil_voltage")


def may_split_across_rows(key: str) -> bool:
    return key in SPLIT_RANGE_KEYS or key in PASS_CRITERIA_KEYS or _MODES.get(key) == ITEMS


def comparison_mode(key: str) -> str:
    """부록 A에 없는 키는 범위 포함으로 비교한다(단위가 글자 그대로 같을 때만 비교된다)."""
    return _MODES.get(key, RANGE)


def _lookup(key: str, unit: str | None) -> _Unit:
    table = _UNITS.get(key)
    # 단위 이름 안의 띄어쓰기는 지운다("% RH" = "%RH"). AI가 단위를 띄어 쓰면 변환 불가가 되던 버그(C-DEV-03 3.6.4, 2026-11-26).
    # 표에 공백이 든 단위 이름은 없어서 다른 단위와 헷갈리지 않는다.
    name = "".join((unit or "").split())
    if table is None:
        return _Unit(kind=f"raw:{name}", factor=1)
    if name not in table and table is _COUNT and name.lower() in table:
        name = name.lower()
    if name not in table:
        raise UnitUnconvertible(f"{key}에서 쓸 수 없는 단위: {unit!r}")
    return table[name]


def unit_kind(key: str, unit: str | None) -> str:
    return _lookup(key, unit).kind


def to_base(key: str, value: float, unit: str | None) -> float:
    return value * _lookup(key, unit).factor


def from_base(key: str, value: float, unit: str | None) -> float:
    return value / _lookup(key, unit).factor


def known_condition_keys() -> tuple[str, ...]:
    """Spec 부록 A에 있는 조건 키(AI에게 이 안에서만 고르게 한다)."""
    return tuple(_MODES)
