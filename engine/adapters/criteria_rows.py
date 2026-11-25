"""판정 기준표 행(Supabase judgement_criteria, 또는 저장소의 시드 CSV) → 엔진의 CriterionRange.

새 판(version_label)이 들어오면 앞 판 행도 남으므로(기준표 화면에서 이력을 본다) 엔진은 가장 최신 판만 쓴다.
규격 칸 "ISO 16750-4:2010"은 번호와 판(연도)으로 나눈다. 값 하나(value)만 있는 행은 최소=최대로 본다.
"""

import csv
import re
from pathlib import Path

from engine.adapters.supabase_rest import RestError, SupabaseRest
from engine.domain.criteria import CriterionRange
from engine.usecases.case_ports import StoreFailed

_EDITION = re.compile(r"^(?P<id>.+?):(?P<edition>\d{4})$")


def _number(value) -> float | None:
    return None if value is None or value == "" else float(value)


def _split_standard(standard: str) -> tuple[str, str | None]:
    found = _EDITION.match(standard.strip())
    return (found["id"].strip(), found["edition"]) if found else (standard.strip(), None)


def latest_ranges(rows: list[dict]) -> tuple[CriterionRange, ...]:
    if not rows:
        return ()
    latest = max(row.get("version_label") or "" for row in rows)
    ranges = []
    for row in rows:
        if (row.get("version_label") or "") != latest:
            continue
        standard_id, edition = _split_standard(row["standard"])
        single = _number(row.get("value"))
        low, high = _number(row.get("min")), _number(row.get("max"))
        if single is not None and low is None and high is None:
            low = high = single
        ranges.append(CriterionRange(standard_id, edition, row["clause"], row["condition_key"], low, high, row.get("unit") or None))
    return tuple(ranges)


def criteria_from_csv(path: Path) -> tuple[CriterionRange, ...]:
    """채점 도구(engine.devtools.run_case)용: 저장소의 시드 CSV를 읽는다."""
    with path.open(encoding="utf-8", newline="") as handle:
        return latest_ranges(list(csv.DictReader(handle)))


def criteria_from_supabase(rest: SupabaseRest) -> tuple[CriterionRange, ...]:
    """서버용: DB의 판정 기준표(시드가 들어간 것)를 읽는다."""
    try:
        rows = rest.call("GET", "/rest/v1/judgement_criteria", query={
            "select": "standard,clause,condition_key,min,max,value,unit,version_label"})
    except RestError as error:
        raise StoreFailed("판정 기준표 읽기(judgement_criteria)", error.detail) from None
    return latest_ranges(rows or [])
