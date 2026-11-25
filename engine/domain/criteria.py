"""규격 코드만 적은 요구를 판정 기준표로 풀기(라벨링 지침서 S9, 2026-11-25 확정, 2차 엔진).

"ISO 16750-4 code G"처럼 값 없이 코드만 적은 요구는 기준표에 그 코드 행이 있으면 그 값으로 조건을 채워 판정한다.
요구에 이미 같은 조건 키의 값이 있으면 요구 값을 쓴다(요구가 우선). 판이 적혀 있으면 같은 판의 행만 쓰고,
없으면 기준표 행의 판을 쓴다(지침서 4.1). 같은 코드에 값이 다른 행이 둘 이상이면 고르지 않고 그대로 둔다(확인 필요로 남음).
"""

import re
from dataclasses import dataclass, replace

from engine.domain.codes import STANDARD_KEY
from engine.domain.models import Condition, Requirement


@dataclass(frozen=True)
class CriterionRange:
    standard_id: str  # 판을 뺀 규격 번호(ISO 16750-4)
    edition: str | None  # 판(연도). 없으면 None
    clause: str  # 조항 이름(Operating temperature code G)
    condition_key: str
    min: float | None
    max: float | None
    unit: str | None


def _norm(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _rows_for(standard: Condition, table: tuple[CriterionRange, ...] | list[CriterionRange]) -> list[CriterionRange]:
    code = re.compile(rf"\bcode\s+{re.escape(_norm(standard.code))}\b")
    return [
        row for row in table
        if _norm(row.standard_id) == _norm(standard.value)
        and (not standard.edition or _norm(row.edition) == _norm(standard.edition))
        and code.search(_norm(row.clause))
    ]


def expand_standard_codes(requirement: Requirement, table) -> tuple[Requirement, str | None]:
    """기준표로 채운 요구와, 채웠으면 판정 근거에 남길 메모(어느 규격·판·조항)를 돌려준다."""
    standards = [c for c in requirement.conditions if c.key == STANDARD_KEY and c.code and c.value]
    own_keys = {c.key for c in requirement.conditions}
    added: list[Condition] = []
    used: list[CriterionRange] = []
    for standard in standards:
        by_key: dict[str, set[tuple]] = {}
        for row in _rows_for(standard, table):
            by_key.setdefault(row.condition_key, set()).add((row.min, row.max, row.unit))
            used.append(row)
        for key, values in by_key.items():
            if key in own_keys or len(values) != 1:
                continue  # 요구 값이 우선이고, 값이 갈리면 고르지 않는다
            low, high, unit = next(iter(values))
            added.append(Condition(key, min=low, max=high, unit=unit))
    if not added:
        return requirement, None
    sources = sorted({f"{r.standard_id}:{r.edition} {r.clause}" if r.edition else f"{r.standard_id} {r.clause}"
                      for r in used if r.condition_key in {c.key for c in added}})
    note = f"규격 코드를 판정 기준표로 풀었음: {', '.join(sources)}"
    return replace(requirement, conditions=requirement.conditions + tuple(added)), note
