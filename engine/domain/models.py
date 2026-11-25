"""엔진 층 사이를 오가는 단순한 값(판정결과-모양.md 3~5절과 같은 뜻)."""

from dataclasses import dataclass

from engine.domain.codes import RESULT_PASS, RULE_VERSION


@dataclass(frozen=True)
class Condition:
    """조건 하나. 숫자는 min·max(값 하나면 같은 값), 목록은 items, 분류는 value에 담는다.
    규격(key=standard)은 value=규격 ID, edition=판(연도), code=규격 안의 코드(예: G)다(정답셋 4.1절 {id, edition, code})."""

    key: str
    min: float | None = None
    max: float | None = None
    unit: str | None = None
    items: tuple[str, ...] = ()
    value: str | None = None
    edition: str | None = None
    code: str | None = None

    def has_number(self) -> bool:
        return self.min is not None or self.max is not None


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    conditions: tuple[Condition, ...]
    origin: str = "ai"
    text_original: str = ""


@dataclass(frozen=True)
class TestItem:
    __test__ = False  # pytest가 이름 때문에 시험 클래스로 착각하지 않게 한다

    test_item_id: str
    conditions: tuple[Condition, ...]
    result: str = RESULT_PASS
    text_original: str = ""


@dataclass(frozen=True)
class Match:
    test_item_id: str
    confidence: float


@dataclass(frozen=True)
class MissingCondition:
    """빠진 범위(경계 포함 여부와 함께) 또는 빠진 항목. 한 항목에는 둘 중 하나만 있다."""

    key: str
    min: float | None = None
    min_inclusive: bool = True
    max: float | None = None
    max_inclusive: bool = True
    unit: str | None = None
    items: tuple[str, ...] = ()


@dataclass(frozen=True)
class Verdict:
    requirement_id: str
    verdict: str
    reasons: tuple[str, ...] = ()
    missing_conditions: tuple[MissingCondition, ...] = ()
    used_test_ids: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    min_used_confidence: float | None = None
    combined_rows: bool = False
    edition_value_compared: bool = False
    rule_version: str = RULE_VERSION
