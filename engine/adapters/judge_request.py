"""/api/py/judge 요청 모양(판정결과-모양.md 3·4절)의 검사와 도메인 값으로의 변환.

api/ 폴더의 .py는 Vercel이 각각 함수로 배포하므로, 요청 모델은 엔진 어댑터에 둔다.
"""

from typing import Literal

from pydantic import BaseModel, Field

from engine.adapters.contract_json import requirement_from_json, test_item_from_json
from engine.domain.models import Match, Requirement, TestItem
from engine.usecases.ports import MatchResult


class ConditionIn(BaseModel):
    key: str
    min: float | None = None
    max: float | None = None
    unit: str | None = None
    items: list[str] = []
    value: str | dict | None = None  # 규격은 {"id", "edition", "code"}
    edition: str | None = None
    code: str | None = None


class RequirementIn(BaseModel):
    requirement_id: str
    origin: Literal["ai", "manual"] = "ai"
    text_original: str = ""
    conditions: list[ConditionIn] = []
    source: dict | None = None  # 원문 위치. 응답에 그대로 돌려줘 채점이 정답과 잇게 한다


class TestItemIn(BaseModel):
    __test__ = False  # pytest가 이름 때문에 시험 클래스로 착각하지 않게 한다

    test_item_id: str
    result: Literal["pass", "fail", "not_recorded"] = "pass"
    text_original: str = ""
    conditions: list[ConditionIn] = []


class MatchIn(BaseModel):
    test_item_id: str
    confidence: float = Field(ge=0, le=1)


class MatchEntryIn(BaseModel):
    requirement_id: str
    matches: list[MatchIn] = []
    candidates: list[MatchIn] = []


class JudgeRequest(BaseModel):
    case_kind: Literal["same_project", "carry_over"]
    requirements: list[RequirementIn]
    test_items: list[TestItemIn] = []
    matches: list[MatchEntryIn] = []

    def to_domain(self) -> tuple[list[Requirement], list[TestItem], dict[str, MatchResult]]:
        requirements = [requirement_from_json(r.model_dump()) for r in self.requirements]
        test_items = [test_item_from_json(t.model_dump()) for t in self.test_items]
        match_results = {entry.requirement_id: _match_result(entry) for entry in self.matches}
        return requirements, test_items, match_results


def _match_result(entry: MatchEntryIn) -> MatchResult:
    matches = tuple(Match(m.test_item_id, m.confidence) for m in entry.matches)
    # 후보를 따로 주지 않으면 짝 자체를 채점용 후보로 쓴다(확신도 높은 순).
    candidates = tuple(Match(m.test_item_id, m.confidence) for m in entry.candidates) or tuple(
        sorted(matches, key=lambda m: (-m.confidence, m.test_item_id))
    )
    return MatchResult(matches, candidates)
