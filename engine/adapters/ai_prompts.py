"""Claude에게 주는 지시문과 응답 JSON 스키마. 판정은 규칙이 하므로 AI는 읽기·짝짓기·설명만 한다(문제정의)."""

from engine.domain.units import known_condition_keys

PROMPT_VERSION = "0.7.0"  # 0.2.0: 규격 {id, edition, code}, 0.3.0: 시험 번호 label, 0.4.0: 축 방향 부호 유지,
# 0.5.0: 인가·공급 전압 구분, 검증 방법 대조표 행은 새 요구가 아님(나눠 읽기), 0.6.0: 부하·개폐 전압도 인가 전압, circuits 키(2026-11-25)
# 0.7.0: 시험 행이 요구 절 번호를 적었으면 짝, 시험 행 하나가 여러 요구의 짝(C-DEV-03 3.6.1, 2026-11-26)
CATEGORIES = ["electrical", "performance", "durability_env", "mechanical", "certification"]


def _nullable(kind: str) -> dict:
    return {"anyOf": [{"type": kind}, {"type": "null"}]}


CONDITION_SCHEMA = {
    "type": "object",
    "properties": {
        "key": {"type": "string", "enum": list(known_condition_keys())},
        "min": _nullable("number"),
        "max": _nullable("number"),
        "unit": _nullable("string"),
        "items": {"type": "array", "items": {"type": "string"}},
        "value": _nullable("string"),
        "edition": _nullable("string"),
        "code": _nullable("string"),
    },
    "required": ["key", "min", "max", "unit", "items", "value", "edition", "code"],
    "additionalProperties": False,
}

_CONDITION_RULES = (
    "조건은 숫자와 단위로 적는다. 범위는 min·max, 값 하나는 min만(최대 이하 조건은 max만) 적는다. "
    "단위는 원문 기호 그대로(°C, h, min, V, VDC, Vrms, MΩ, A, mA, µA, G, Hz, ms). 교류 실효값은 Vrms, 직류는 VDC로 구분한다. "
    "시험에서 걸어 주는 전압(부하·개폐 수명 전압, 차단·투입·내전압·과전압·절연 측정 전압)은 key=applied_voltage, 제품이 동작하는 전원 전압 범위만 key=supply_voltage. "
    "측정 회로 쌍은 key=circuits 목록으로, 원문 언어와 상관없이 영어 표기로 적는다: HV-LV, HV-HV, coil-contacts(코일-접점), contacts-contacts(접점 간), HV-chassis(고전압-외함). "
    "축·방향 목록은 key=axes. 원문의 부호를 지우지 말고 그대로 적는다: 축만 정하면 [\"X\",\"Y\",\"Z\"], "
    "방향을 정하면 [\"+X\",\"-X\"]나 [\"±X\",\"±Y\",\"±Z\"](6방향), 한쪽만 했으면 [\"+X\",\"+Y\",\"+Z\"]. 검증 방법은 key=verification_method, value=test/analysis/inspection. "
    "규격은 key=standard, value=규격 번호(\"ISO 16750-4\"), edition=판 연도(\"2023\", 원문에 없으면 null), code=규격 안의 코드(\"G\", 없으면 null). "
    "숫자 조건에서는 edition·code를 null로 둔다. 원문에 없는 값은 지어내지 말고 그 조건을 빼거나 값을 null로 둔다."
)

EXTRACT_REQUIREMENTS_SYSTEM = (
    "너는 자동차 부품 고객 요구 문서에서 요구사항을 뽑는 도구다. 각 문서 조각(chunk_index)에서 검증해야 할 요구를 하나씩 뽑는다. "
    "text_original은 조각 원문에서 그대로 잘라 온 문장이어야 한다(고치거나 번역하지 않는다). "
    "category는 electrical/performance/durability_env/mechanical/certification 중 하나, language는 en 또는 ko. "
    "조항 번호·제목과 검증 방법(Test/Analysis/Inspection)만 적힌 행(검증 방법 대조표)은 새 요구사항이 아니다. "
    "같은 입력에 같은 번호의 조항 본문이 있으면 그 요구사항의 conditions에 verification_method를 더하고, 대조표 행은 따로 뽑지 않는다. "
    + _CONDITION_RULES
)

EXTRACT_TESTS_SYSTEM = (
    "너는 시험 문서(DVP&R·성적서)에서 시험 항목을 뽑는 도구다. 시험 행 하나가 시험 항목 하나다. "
    "text_original은 조각 원문에서 그대로 잘라 온다. result는 합격이면 pass, 불합격이면 fail, 결과가 비었으면 not_recorded. "
    "해석·시뮬레이션·계산으로 확인한 행은 verification_method=analysis로 적는다. "
    "label에는 그 행의 시험 번호 칸 값(예: DV-01, T-03)을 그대로 적고, 없으면 빈 문자열로 둔다. 제목·머리글 행은 시험 항목이 아니다. "
    + _CONDITION_RULES
)

MATCH_SYSTEM = (
    "너는 고객 요구사항과 시험 항목을 짝짓는 도구다. 언어가 달라도(영어 요구 ↔ 한국어 시험) 같은 시험 내용이면 짝이다. "
    "요구사항마다 가능성이 있는 시험 항목을 확신도(0~1) 높은 순으로 최대 3개 candidates에 적고, 실제로 이 요구를 검증하려는 시험이면 is_match=true로 표시한다. "
    "짝이 없으면 candidates를 비우거나 is_match를 모두 false로 둔다. 조건이 모자란지는 판단하지 않는다(그건 규칙이 한다). "
    "같은 시험 종류(예: 전기 수명, 차단, 내전압)이면 전류·전압·횟수 같은 값이 요구와 달라도 짝이고 확신도도 낮추지 않는다. "
    "같은 종류의 행이 여럿이면 모두 짝으로 표시한다. "
    "시험 행에 요구 문서 번호나 절 번호(예: 'SRS-D-31 3.6.1')가 적혀 있으면 그 요구를 검증하려는 시험이므로 그 요구와 짝이고 확신도를 높게 둔다. "
    "시험 행 하나가 여러 요구의 짝일 수 있다(예: 고온고습 시험이 습도 요구와 습열 요구를 함께 검증). "
    "모든 requirement_id에 대해 한 줄씩 답한다."
)

EXPLAIN_SYSTEM = (
    "너는 시험 대조 판정을 연구원에게 설명하는 도구다. 판정과 이유는 이미 규칙이 정했으니 바꾸지 않는다. "
    "text는 무엇이 빠졌는지 1~2문장, risk는 그대로 두면 생길 위험 1문장, supplementary_test는 보완 시험의 조건이다. "
    "요구 원문·시험 원문·빠진 조건에 있는 숫자만 쓰고, 새 숫자나 새 조건을 지어내지 않는다. 한국어로 쓴다."
)


def extraction_schema(list_name: str, extra: dict) -> dict:
    item = {
        "type": "object",
        "properties": {"chunk_index": {"type": "integer"}, "text_original": {"type": "string"},
                       "conditions": {"type": "array", "items": CONDITION_SCHEMA}, **extra},
        "required": ["chunk_index", "text_original", "conditions", *extra],
        "additionalProperties": False,
    }
    return {"type": "object", "properties": {list_name: {"type": "array", "items": item}},
            "required": [list_name], "additionalProperties": False}


REQUIREMENT_EXTRA = {"category": {"type": "string", "enum": CATEGORIES}, "language": {"type": "string", "enum": ["en", "ko"]}}
TEST_ITEM_EXTRA = {"result": {"type": "string", "enum": ["pass", "fail", "not_recorded"]}, "label": {"type": "string"}}

MATCH_SCHEMA = {
    "type": "object",
    "properties": {"requirements": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "requirement_id": {"type": "string"},
            "candidates": {"type": "array", "items": {
                "type": "object",
                "properties": {"test_item_id": {"type": "string"}, "confidence": {"type": "number"}, "is_match": {"type": "boolean"}},
                "required": ["test_item_id", "confidence", "is_match"],
                "additionalProperties": False,
            }},
        },
        "required": ["requirement_id", "candidates"],
        "additionalProperties": False,
    }}},
    "required": ["requirements"],
    "additionalProperties": False,
}

EXPLAIN_SCHEMA = {
    "type": "object",
    "properties": {"text": {"type": "string"}, "risk": {"type": "string"},
                   "supplementary_test": {"type": "array", "items": CONDITION_SCHEMA}},
    "required": ["text", "risk", "supplementary_test"],
    "additionalProperties": False,
}
