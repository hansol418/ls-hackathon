"""규격판 비교(S7, 2026-11-25 변경: 정현·원준 제안, 한솔 동의).

요구가 판을 정했는데 짝 시험의 판이 다르면 값이 같아도 충족으로 보지 않는다. 판이 바뀌면 문서에 적히지 않은
시험 방법이 바뀔 수 있고, 옛 판 결과를 인정할지는 연구원이 정할 일이기 때문이다.
"""

from collections.abc import Sequence

from engine.domain.codes import STANDARD_KEY
from engine.domain.models import Condition, Requirement, TestItem


def standard_of(conditions: Sequence[Condition]) -> Condition | None:
    return next((c for c in conditions if c.key == STANDARD_KEY and c.value), None)


def split_by_edition(requirement: Requirement, passing: Sequence[TestItem]) -> tuple[list[TestItem], list[TestItem]]:
    """(판이 같거나 판을 알 수 없는 시험, 같은 규격인데 판이 다른 시험)."""
    required = standard_of(requirement.conditions)
    if required is None or not required.edition:
        return list(passing), []
    same, other = [], []
    for test in passing:
        (other if _different_edition(required, standard_of(test.conditions)) else same).append(test)
    return same, other


def _different_edition(required: Condition, tested: Condition | None) -> bool:
    if tested is None or not tested.edition:
        return False  # 시험 쪽 판을 모르면 판은 비교하지 않고 값만 비교한다(S7 규칙 1)
    if _plain(tested.value) != _plain(required.value):
        return False  # 다른 규격이면 판 문제가 아니다
    return _plain(tested.edition) != _plain(required.edition)


def _plain(text: str | None) -> str:
    return "".join((text or "").split()).casefold()
