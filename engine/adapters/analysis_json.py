"""분석 결과 → JSON(판정결과-모양.md 3~5절). API 응답과 개발용 실행 결과가 같은 모양을 쓴다."""

from dataclasses import asdict
from typing import Any

from engine.adapters.ai_prompts import PROMPT_VERSION
from engine.adapters.contract_json import condition_to_json
from engine.domain.explanation_guard import Explanation
from engine.usecases.ports import MatchResult, SourceLocation
from engine.usecases.records import DocumentError, RequirementRecord, TestItemRecord


def source_to_json(location: SourceLocation) -> dict[str, Any]:
    return {k: v for k, v in asdict(location).items() if v is not None}


def requirement_to_json(record: RequirementRecord) -> dict[str, Any]:
    requirement = record.requirement
    return {
        "requirement_id": requirement.requirement_id,
        "origin": requirement.origin,
        "source": source_to_json(record.source),
        "text_original": requirement.text_original,
        "category": record.category,
        "language": record.language,
        "conditions": [condition_to_json(c) for c in requirement.conditions],
    }


def test_item_to_json(record: TestItemRecord) -> dict[str, Any]:
    item = record.test_item
    return {
        "test_item_id": item.test_item_id,
        "source": source_to_json(record.source),
        "result": item.result,
        "text_original": item.text_original,
        "conditions": [condition_to_json(c) for c in item.conditions],
    }


test_item_to_json.__test__ = False  # pytest가 이름 때문에 시험으로 착각하지 않게 한다


def document_error_to_json(error: DocumentError) -> dict[str, Any]:
    return asdict(error)


def matches_to_json(results: dict[str, MatchResult], order: list[str]) -> list[dict[str, Any]]:
    def as_list(matches):
        return [{"test_item_id": m.test_item_id, "confidence": m.confidence} for m in matches]

    return [
        {"requirement_id": rid, "matches": as_list(results[rid].matches), "candidates": as_list(results[rid].candidates)}
        for rid in order
        if rid in results
    ]


def explanation_to_json(explanation: Explanation | None) -> dict[str, Any] | None:
    if explanation is None:
        return None
    return {"text": explanation.text, "risk": explanation.risk,
            "supplementary_test": [condition_to_json(c) for c in explanation.supplementary_test]}


def ai_to_json(asker) -> dict[str, Any]:
    return {"providers_used": list(asker.providers_used()), "switch_reason": asker.switch_reason, "prompt_version": PROMPT_VERSION}
