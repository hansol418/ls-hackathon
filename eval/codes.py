"""판정·이유·일괄 제외 사유 코드와 한국어 이름.

코드 값은 판정결과-모양(PR #6)과 11/25 팀 결정을 따른다. 화면·보고서 글자는 여기 한 곳에서만 바꾼다.
"""

SATISFIED = "satisfied"
PARTIAL = "partial"
MISSING = "missing"
NEEDS_REVIEW = "needs_review"

VERDICTS = (SATISFIED, PARTIAL, MISSING, NEEDS_REVIEW)

# 쪼갠 요구를 하나로 모을 때 "가장 나쁜 판정"을 고르는 순서(정답셋-모양 6절 2번).
VERDICT_SEVERITY = {MISSING: 3, PARTIAL: 2, NEEDS_REVIEW: 1, SATISFIED: 0}

VERDICT_KO = {
    SATISFIED: "충족",
    PARTIAL: "부분 검증",
    MISSING: "누락",
    NEEDS_REVIEW: "확인 필요",
}

PARTIAL_REASONS = ("condition_subset", "below_criteria", "method_mismatch", "insufficient_samples")
NEEDS_REVIEW_REASONS = (
    "unreadable",
    "value_missing",
    "unit_unconvertible",
    "edition_incomparable",
    "low_match_confidence",
    "method_unspecified",
)

REASON_KO = {
    "condition_subset": "조건 일부",
    "below_criteria": "기준값 미달",
    "method_mismatch": "검증 방법 불일치",
    "insufficient_samples": "표본 수 부족",
    "unreadable": "읽지 못함",
    "value_missing": "값 없음",
    "unit_unconvertible": "단위 변환 불가",
    "edition_incomparable": "규격판 다름",
    "low_match_confidence": "짝 확신도 낮음",
    "method_unspecified": "검증 방법 미정",
}

# 일괄 확정 제외 사유. 비어 있으면 일괄 확정 대상이다.
CONFIDENCE_BELOW_THRESHOLD = "confidence_below_threshold"
BULK_EXCLUDE_REASONS = (
    CONFIDENCE_BELOW_THRESHOLD,
    "combined_rows",
    "edition_value_compared",
    "manual_requirement",
)

MANUAL_ORIGIN = "manual"


def verdict_from_text(text):
    """코드나 한국어 판정 이름을 코드로 바꾼다. 모르는 값이면 None."""
    if text is None:
        return None
    cleaned = str(text).strip()
    if cleaned in VERDICTS:
        return cleaned
    by_korean = {ko.replace(" ", ""): code for code, ko in VERDICT_KO.items()}
    return by_korean.get(cleaned.replace(" ", ""))


def reason_from_text(text):
    """코드나 한국어 이유 이름을 코드로 바꾼다. 모르는 값은 그대로 돌려준다(조용히 버리지 않기 위해)."""
    cleaned = str(text).strip()
    if cleaned in REASON_KO:
        return cleaned
    by_korean = {ko.replace(" ", ""): code for code, ko in REASON_KO.items()}
    return by_korean.get(cleaned.replace(" ", ""), cleaned)
