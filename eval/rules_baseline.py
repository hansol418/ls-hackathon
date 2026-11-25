"""규칙만의 점수(상한선): 사람이 확인한 조건과 정답 짝을 그대로 넣어 판정 규칙만 채점한다.

읽기·짝짓기가 완벽할 때 규칙이 몇 점인지 보려는 것이다. 정답 짝을 읽으므로 **개발용 세트에만** 쓴다(Spec NFR-004).
"""

import json
from pathlib import Path
from typing import Any

from engine.adapters.contract_json import requirement_from_json, test_item_from_json, verdict_to_json
from engine.domain.bulk import bulk_exclude_reasons
from engine.domain.judge import judge_requirement
from engine.domain.models import Match

PERFECT_CONFIDENCE = 1.0


def build_results(case_dir: Path) -> dict[str, Any]:
    case = _read(case_dir / "case.json")
    if case.get("split") != "dev":
        raise ValueError(f"{case_dir}: 규칙 상한선은 개발용 세트(split=dev)에만 쓴다. 지금 split={case.get('split')!r}")
    raw_requirements = _read(case_dir / "requirements.json")
    test_items = {t["test_item_id"]: test_item_from_json(t) for t in _read(case_dir / "test_items.json")}
    labels = {label["requirement_id"]: label for label in _read(case_dir / "gold.json")["labels"]}
    verdicts = []
    for raw in raw_requirements:
        requirement = requirement_from_json(raw)
        expected = labels[requirement.requirement_id]["match"]["test_item_ids"]
        matches = [Match(test_item_id, PERFECT_CONFIDENCE) for test_item_id in expected]
        verdict = judge_requirement(requirement, matches, test_items)
        row = verdict_to_json(verdict, bulk_exclude_reasons(verdict, requirement))
        row["candidates"] = [{"test_item_id": m.test_item_id, "confidence": m.confidence} for m in matches]
        verdicts.append(row)
    return {"case_id": case["case_id"], "mode": "rules_baseline", "requirements": raw_requirements, "verdicts": verdicts}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))
