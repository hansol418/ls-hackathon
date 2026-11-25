"""판정결과-모양.md 2절의 코드 값. 화면 글자는 표시 사전에서 따로 바꾼다."""

RULE_VERSION = "0.3.1"  # 0.3.1: 단위 안 띄어쓰기 무시(S8 3.6.4, 판정 순서는 그대로). 0.3.0: S9 규격 코드만 적은 요구는 판정 기준표로 풀어 판정(2026-11-26). 0.2.0: S10 한 행이 같이 거는 조건을 덮음, 키 없음은 값 없음, 값 하나 온도·습도 스트레스는 센 쪽(2026-11-25)

SATISFIED = "satisfied"
PARTIAL = "partial"
MISSING = "missing"
NEEDS_REVIEW = "needs_review"

CONDITION_SUBSET = "condition_subset"
BELOW_CRITERIA = "below_criteria"
METHOD_MISMATCH = "method_mismatch"
INSUFFICIENT_SAMPLES = "insufficient_samples"
PARTIAL_REASON_ORDER = (CONDITION_SUBSET, BELOW_CRITERIA, METHOD_MISMATCH, INSUFFICIENT_SAMPLES)

UNREADABLE = "unreadable"
VALUE_MISSING = "value_missing"
UNIT_UNCONVERTIBLE = "unit_unconvertible"
EDITION_INCOMPARABLE = "edition_incomparable"
LOW_MATCH_CONFIDENCE = "low_match_confidence"
METHOD_UNSPECIFIED = "method_unspecified"
NEEDS_REVIEW_REASON_ORDER = (
    UNREADABLE,
    VALUE_MISSING,
    UNIT_UNCONVERTIBLE,
    EDITION_INCOMPARABLE,
    LOW_MATCH_CONFIDENCE,
    METHOD_UNSPECIFIED,
)

RESULT_PASS = "pass"
RESULT_FAIL = "fail"
RESULT_NOT_RECORDED = "not_recorded"

METHOD_TEST = "test"
VERIFICATION_METHOD_KEY = "verification_method"
STANDARD_KEY = "standard"

# 카드 결정(2026-11-25): 0.5 미만 짝은 판정에 쓰지 않고, 0.8 미만 짝으로 낸 충족은 일괄 확정에서 뺀다.
MATCH_CONFIDENCE_THRESHOLD = 0.5
BULK_CONFIDENCE_THRESHOLD = 0.8

CONFIDENCE_BELOW_THRESHOLD = "confidence_below_threshold"
COMBINED_ROWS = "combined_rows"
EDITION_VALUE_COMPARED = "edition_value_compared"
MANUAL_REQUIREMENT = "manual_requirement"
ORIGIN_MANUAL = "manual"
