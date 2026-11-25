"""판정결과-모양.md 2절의 코드 값. 화면 글자는 표시 사전에서 따로 바꾼다."""

RULE_VERSION = "0.1.0"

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
STANDARD_EDITION_KEY = "standard_edition"

# 카드 결정(2026-11-25): 0.5 미만 짝은 판정에 쓰지 않고, 0.8 미만 짝으로 낸 충족은 일괄 확정에서 뺀다.
MATCH_CONFIDENCE_THRESHOLD = 0.5
BULK_CONFIDENCE_THRESHOLD = 0.8

CONFIDENCE_BELOW_THRESHOLD = "confidence_below_threshold"
COMBINED_ROWS = "combined_rows"
EDITION_VALUE_COMPARED = "edition_value_compared"
MANUAL_REQUIREMENT = "manual_requirement"
ORIGIN_MANUAL = "manual"
