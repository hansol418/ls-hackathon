"""근거가 약한 충족은 일괄 확정에서 뺀다(Spec FR-040, 한솔 결정 D-3). 비어 있으면 일괄 확정 대상이다."""

from engine.domain.codes import (
    BULK_CONFIDENCE_THRESHOLD,
    COMBINED_ROWS,
    CONFIDENCE_BELOW_THRESHOLD,
    EDITION_VALUE_COMPARED,
    MANUAL_REQUIREMENT,
    ORIGIN_MANUAL,
    SATISFIED,
)
from engine.domain.models import Requirement, Verdict


def bulk_exclude_reasons(verdict: Verdict, requirement: Requirement) -> tuple[str, ...]:
    if verdict.verdict != SATISFIED:
        return ()
    checks = (
        (CONFIDENCE_BELOW_THRESHOLD, _below_threshold(verdict.min_used_confidence)),
        (COMBINED_ROWS, verdict.combined_rows),
        (EDITION_VALUE_COMPARED, verdict.edition_value_compared),
        (MANUAL_REQUIREMENT, requirement.origin == ORIGIN_MANUAL),
    )
    return tuple(code for code, applies in checks if applies)


def _below_threshold(confidence: float | None) -> bool:
    return confidence is not None and confidence < BULK_CONFIDENCE_THRESHOLD
