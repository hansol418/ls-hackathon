"""판정결과-모양.md의 JSON ↔ 도메인 값. 빠진 조건은 정답셋과 같은 평평한 표기로 낸다."""

from typing import Any

from engine.domain.codes import STANDARD_KEY
from engine.domain.models import Condition, MissingCondition, Requirement, TestItem, Verdict


def condition_from_json(raw: dict[str, Any]) -> Condition:
    value, edition, code = raw.get("value"), raw.get("edition"), raw.get("code")
    if isinstance(value, dict):
        # 규격은 정답셋 4.1절 모양 {"id", "edition", "code"}로도 온다.
        value, edition, code = value.get("id"), value.get("edition", edition), value.get("code", code)
    return Condition(
        key=raw["key"],
        min=_number(raw.get("min")),
        max=_number(raw.get("max")),
        unit=raw.get("unit"),
        items=tuple(raw.get("items") or ()),
        value=value,
        edition=_text(edition),
        code=_text(code),
    )


def requirement_from_json(raw: dict[str, Any]) -> Requirement:
    return Requirement(
        requirement_id=raw["requirement_id"],
        conditions=tuple(condition_from_json(c) for c in raw.get("conditions", [])),
        origin=raw.get("origin", "ai"),
        text_original=raw.get("text_original", ""),
    )


def test_item_from_json(raw: dict[str, Any]) -> TestItem:
    return TestItem(
        test_item_id=raw["test_item_id"],
        conditions=tuple(condition_from_json(c) for c in raw.get("conditions", [])),
        result=raw.get("result", "pass"),
        text_original=raw.get("text_original", ""),
    )


def missing_condition_to_json(gap: MissingCondition) -> dict[str, Any]:
    if gap.items:
        return {"key": gap.key, "missing_items": list(gap.items)}
    return {
        "key": gap.key,
        "min": gap.min,
        "min_inclusive": gap.min_inclusive,
        "max": gap.max,
        "max_inclusive": gap.max_inclusive,
        "unit": gap.unit,
    }


def verdict_to_json(verdict: Verdict, bulk_exclude_reasons: tuple[str, ...]) -> dict[str, Any]:
    return {
        "requirement_id": verdict.requirement_id,
        "verdict": verdict.verdict,
        "reasons": list(verdict.reasons),
        "missing_conditions": [missing_condition_to_json(m) for m in verdict.missing_conditions],
        "used_test_item_ids": list(verdict.used_test_ids),
        "notes": list(verdict.notes),
        "bulk_exclude_reasons": list(bulk_exclude_reasons),
        "rule_version": verdict.rule_version,
    }


def _number(value: Any) -> float | None:
    return None if value is None else float(value)


def _text(value: Any) -> str | None:
    return None if value in (None, "") else str(value)


def condition_to_json(condition: Condition) -> dict[str, Any]:
    value: Any = condition.value
    if condition.key == STANDARD_KEY:
        value = {"id": condition.value, "edition": condition.edition, "code": condition.code}
    return {
        "key": condition.key,
        "min": condition.min,
        "max": condition.max,
        "unit": condition.unit,
        "items": list(condition.items),
        "value": value,
    }
