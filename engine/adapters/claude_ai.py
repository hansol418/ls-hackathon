"""ports.py의 Extractor·Matcher·Explainer를 Claude로 구현한다. 응답은 받은 뒤 코드가 한 번 더 검사한다."""

import json
from collections.abc import Sequence
from typing import Any

from engine.adapters import claude_prompts as prompts
from engine.adapters.claude_call import ClaudeSettings, ask_json
from engine.adapters.contract_json import condition_from_json, missing_condition_to_json
from engine.domain.explanation_guard import Explanation
from engine.domain.models import Match, Requirement, TestItem, Verdict
from engine.usecases.ports import AiCallFailed, ExtractedRequirement, ExtractedTestItem, MatchResult, TextChunk

__all__ = ["ClaudeExplainer", "ClaudeExtractor", "ClaudeMatcher", "ClaudeSettings"]


def _chunks_prompt(chunks: Sequence[TextChunk]) -> str:
    return "\n\n".join(f"[chunk_index {i}]\n{chunk.text}" for i, chunk in enumerate(chunks))


def _quote(raw: dict, chunk: TextChunk) -> str:
    # 인용은 원문에서 그대로 자른 문장이어야 한다(Spec FR-041). AI가 고쳐 썼으면 조각 원문 전체를 쓴다.
    quote = (raw.get("text_original") or "").strip()
    return quote if quote and quote in chunk.text else chunk.text


class ClaudeExtractor:
    def __init__(self, client: Any, settings: ClaudeSettings) -> None:
        self.client, self.settings = client, settings

    def extract_requirements(self, chunks: Sequence[TextChunk]) -> list[ExtractedRequirement]:
        rows = self._extract(chunks, (prompts.EXTRACT_REQUIREMENTS_SYSTEM, "requirements", prompts.REQUIREMENT_EXTRA))
        return [
            ExtractedRequirement(chunk.location, _quote(raw, chunk), _conditions(raw), raw["category"], raw["language"])
            for raw, chunk in rows
        ]

    def extract_test_items(self, chunks: Sequence[TextChunk]) -> list[ExtractedTestItem]:
        rows = self._extract(chunks, (prompts.EXTRACT_TESTS_SYSTEM, "test_items", prompts.TEST_ITEM_EXTRA))
        return [ExtractedTestItem(chunk.location, _quote(raw, chunk), _conditions(raw), raw["result"]) for raw, chunk in rows]

    def _extract(self, chunks: Sequence[TextChunk], spec: tuple[str, str, dict]) -> list[tuple[dict, TextChunk]]:
        """spec = (지시문, 응답 목록 이름, 목록 항목에 더할 칸)."""
        if not chunks:
            return []
        system, list_name, extra = spec
        schema = prompts.extraction_schema(list_name, extra)
        reply = ask_json(self.client, self.settings, (system, _chunks_prompt(chunks)), schema)
        rows = []
        for raw in reply.get(list_name, []):
            index = raw.get("chunk_index")
            if not isinstance(index, int) or not 0 <= index < len(chunks):
                raise AiCallFailed(f"AI가 없는 문서 조각 번호({index})를 가리킴")
            rows.append((raw, chunks[index]))
        return rows


def _conditions(raw: dict) -> tuple:
    return tuple(condition_from_json(c) for c in raw.get("conditions", []))


class ClaudeMatcher:
    def __init__(self, client: Any, settings: ClaudeSettings) -> None:
        self.client, self.settings = client, settings

    def match(self, requirements: Sequence[Requirement], test_items: Sequence[TestItem]) -> dict[str, MatchResult]:
        payload = {
            "requirements": [{"requirement_id": r.requirement_id, "text": r.text_original} for r in requirements],
            "test_items": [{"test_item_id": t.test_item_id, "text": t.text_original} for t in test_items],
        }
        user = json.dumps(payload, ensure_ascii=False)
        reply = ask_json(self.client, self.settings, (prompts.MATCH_SYSTEM, user), prompts.MATCH_SCHEMA)
        known_tests = {t.test_item_id for t in test_items}
        by_requirement = {row.get("requirement_id"): row.get("candidates", []) for row in reply.get("requirements", [])}
        results = {}
        for requirement in requirements:
            if requirement.requirement_id not in by_requirement:
                raise AiCallFailed(f"짝짓기 응답에 요구사항 {requirement.requirement_id}이(가) 없음")
            results[requirement.requirement_id] = _match_result(by_requirement[requirement.requirement_id], known_tests)
        return results


def _match_result(raw_candidates: list[dict], known_tests: set[str]) -> MatchResult:
    kept = [c for c in raw_candidates if c.get("test_item_id") in known_tests]
    ranked = sorted(kept, key=lambda c: (-float(c["confidence"]), c["test_item_id"]))[:3]

    def as_match(c: dict) -> Match:
        return Match(c["test_item_id"], min(1.0, max(0.0, float(c["confidence"]))))

    return MatchResult(tuple(as_match(c) for c in ranked if c.get("is_match")), tuple(as_match(c) for c in ranked))


class ClaudeExplainer:
    def __init__(self, client: Any, settings: ClaudeSettings) -> None:
        self.client, self.settings = client, settings

    def explain(self, requirement: Requirement, verdict: Verdict, used_tests: Sequence[TestItem]) -> Explanation:
        payload = {
            "requirement": requirement.text_original,
            "verdict": verdict.verdict,
            "reasons": list(verdict.reasons),
            "missing_conditions": [missing_condition_to_json(m) for m in verdict.missing_conditions],
            "tests": [t.text_original for t in used_tests],
        }
        user = json.dumps(payload, ensure_ascii=False)
        reply = ask_json(self.client, self.settings, (prompts.EXPLAIN_SYSTEM, user), prompts.EXPLAIN_SCHEMA)
        return Explanation(
            text=reply.get("text", ""),
            risk=reply.get("risk", ""),
            supplementary_test=tuple(condition_from_json(c) for c in reply.get("supplementary_test", [])),
        )
