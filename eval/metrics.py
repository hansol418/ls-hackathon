"""층별 채점 지표(Spec FR-053·054). 입력은 정답셋·엔진 결과 JSON을 읽은 dict이고, 계산만 한다."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from engine.domain.coverage import normalized_item
from engine.domain.units import CATEGORY, RANGE, UnitUnconvertible, comparison_mode, to_base, unit_kind

GAP_VERDICTS = ("partial", "missing")
# 정답셋-모양 6절: 요구를 쪼갠 경우 가장 나쁜 판정을 그 요구의 판정으로 본다.
WORST_FIRST = ("missing", "partial", "needs_review", "satisfied")
Z_95 = 1.959963984540054


@dataclass(frozen=True)
class Ratio:
    numerator: int
    denominator: int
    value: float | None
    low: float | None
    high: float | None


@dataclass(frozen=True)
class Mean:
    value: float | None
    count: int


def wilson(numerator: int, denominator: int) -> tuple[float | None, float | None]:
    if denominator == 0:
        return None, None
    p = numerator / denominator
    z2 = Z_95**2
    center = (p + z2 / (2 * denominator)) / (1 + z2 / denominator)
    half = Z_95 * math.sqrt(p * (1 - p) / denominator + z2 / (4 * denominator**2)) / (1 + z2 / denominator)
    return max(0.0, center - half), min(1.0, center + half)


def ratio(numerator: int, denominator: int) -> Ratio:
    value = numerator / denominator if denominator else None
    return Ratio(numerator, denominator, value, *wilson(numerator, denominator))


def score_case(
    gold_requirements: Sequence[dict], gold_labels: Sequence[dict], engine: dict, gold_test_items: Sequence[dict] = ()
) -> dict[str, Any]:
    joined = _join(gold_requirements, gold_labels, engine)
    scores = _extraction_scores(joined, engine)
    scores.update(_match_scores(joined, _test_id_map(gold_test_items, engine)))
    scores.update(_verdict_scores(joined))
    return scores


def _source_key(source: dict) -> tuple:
    fields = ("document_id", "page", "section", "sheet", "row", "cell")
    return tuple(str(source.get(f)) if source.get(f) is not None else None for f in fields)


def _join(gold_requirements: Sequence[dict], gold_labels: Sequence[dict], engine: dict) -> list[dict]:
    """정답 요구마다 같은 원문 위치에서 나온 엔진 결과(쪼갠 것 포함)를 묶는다. 연구원 추가 요구는 뺀다."""
    verdict_by_id = {v["requirement_id"]: v for v in engine.get("verdicts", [])}
    engine_by_source: dict[tuple, list[tuple[dict, dict | None]]] = {}
    for requirement in engine.get("requirements", []):
        if requirement.get("origin", "ai") == "manual":
            continue
        pair = (requirement, verdict_by_id.get(requirement["requirement_id"]))
        engine_by_source.setdefault(_source_key(requirement["source"]), []).append(pair)
    label_by_id = {label["requirement_id"]: label for label in gold_labels}
    joined = []
    for gold_requirement in gold_requirements:
        if gold_requirement.get("origin", "ai") == "manual":
            continue
        pairs = engine_by_source.get(_source_key(gold_requirement["source"]), [])
        joined.append({"gold_requirement": gold_requirement, "label": label_by_id[gold_requirement["requirement_id"]], "engine": pairs})
    return joined


def _extraction_scores(joined: list[dict], engine: dict) -> dict[str, Any]:
    found = [row for row in joined if row["engine"]]
    gold_sources = {_source_key(row["gold_requirement"]["source"]) for row in joined}
    extra = {
        _source_key(r["source"]) for r in engine.get("requirements", []) if r.get("origin", "ai") != "manual"
    } - gold_sources
    matched_conditions = total_conditions = 0
    for row in found:
        gold_conditions = row["gold_requirement"].get("conditions", [])
        engine_conditions = [_condition_key(c) for r, _ in row["engine"] for c in r.get("conditions", [])]
        total_conditions += len(gold_conditions)
        for condition in gold_conditions:
            key = _condition_key(condition)
            if key in engine_conditions:
                engine_conditions.remove(key)
                matched_conditions += 1
    return {
        "requirement_extraction": ratio(len(found), len(joined)),
        "extra_requirements": len(extra),
        "condition_accuracy": ratio(matched_conditions, total_conditions),
    }


def _condition_key(condition: dict) -> tuple:
    """표기가 달라도 뜻이 같으면 같은 키가 되게 한다: 단위는 기준 단위로 바꾸고(같은 물리량끼리만),
    범위 비교 조건의 값 하나는 min=max로 채우고, 축은 +X/-X를 X로 본다."""
    key = condition["key"]
    low, high = condition.get("min"), condition.get("max")
    if comparison_mode(key) == RANGE and (low is None) != (high is None):
        low = high = low if low is not None else high
    try:
        kind = unit_kind(key, condition.get("unit") or None)
        low, high = (None if v is None else round(to_base(key, float(v), condition.get("unit")), 6) for v in (low, high))
    except UnitUnconvertible:
        kind = f"raw:{condition.get('unit')}"
    items = tuple(sorted({normalized_item(i) for i in condition.get("items") or ()}))
    return (key, low, high, kind, items, condition.get("value") if comparison_mode(key) == CATEGORY else None)


def _test_id_map(gold_test_items: Sequence[dict], engine: dict) -> dict[str, str]:
    """엔진 시험 항목 번호 → 정답 번호. 엔진이 번호를 새로 붙이므로 원문 위치로 잇는다(정답셋-모양 6절과 같은 원칙)."""
    gold_by_source = {_source_key(t["source"]): t["test_item_id"] for t in gold_test_items}
    return {
        t["test_item_id"]: gold_by_source[_source_key(t["source"])]
        for t in engine.get("test_items", [])
        if _source_key(t["source"]) in gold_by_source
    }


def _match_scores(joined: list[dict], test_id_map: dict[str, str]) -> dict[str, Ratio]:
    hits_1 = hits_3 = total = 0
    for row in joined:
        expected = set(row["label"].get("match", {}).get("test_item_ids", []))
        if not expected:
            continue
        total += 1
        candidates = sorted(
            (c for _, v in row["engine"] if v for c in v.get("candidates", [])),
            key=lambda c: (-c["confidence"], c["test_item_id"]),
        )
        ranked = [test_id_map.get(c["test_item_id"], c["test_item_id"]) for c in candidates]
        hits_1 += bool(ranked[:1] and ranked[0] in expected)
        hits_3 += bool(expected & set(ranked[:3]))
    return {"match_at_1": ratio(hits_1, total), "match_at_3": ratio(hits_3, total)}


def _engine_verdict(row: dict) -> dict | None:
    verdicts = [v for _, v in row["engine"] if v]
    if not verdicts:
        return None
    worst = min(verdicts, key=lambda v: WORST_FIRST.index(v["verdict"]))
    reasons = {r for v in verdicts for r in v.get("reasons", [])}
    bulk = [r for v in verdicts for r in v.get("bulk_exclude_reasons", [])]
    return {"verdict": worst["verdict"], "reasons": reasons, "bulk_exclude_reasons": bulk}


def _verdict_scores(joined: list[dict]) -> dict[str, Any]:
    counts = {"gaps": 0, "detected": 0, "leaked": 0, "satisfied": 0, "overcheck": 0, "agree": 0,
              "judged": 0, "needs_review": 0, "partial": 0, "partial_hit": 0}
    jaccards: list[float] = []
    for row in joined:
        _count_row(row["label"], _engine_verdict(row), counts, jaccards)
    detection = ratio(counts["detected"], counts["gaps"])
    return {
        "detection_rate": detection,
        "miss_rate": ratio(counts["gaps"] - counts["detected"], counts["gaps"]),
        "overcheck_rate": ratio(counts["overcheck"], counts["satisfied"]),
        "leak": ratio(counts["leaked"], counts["gaps"]),
        "needs_review_rate": ratio(counts["needs_review"], counts["judged"]),
        "verdict_agreement": ratio(counts["agree"], len(joined)),
        "partial_detection": ratio(counts["partial_hit"], counts["partial"]),
        "reason_accuracy": Mean(sum(jaccards) / len(jaccards) if jaccards else None, len(jaccards)),
    }


def _count_row(label: dict, engine: dict | None, counts: dict, jaccards: list[float]) -> None:
    gold_verdict = label["verdict"]
    engine_verdict = engine["verdict"] if engine else None
    if engine:
        counts["judged"] += 1
        counts["needs_review"] += engine_verdict == "needs_review"
    counts["agree"] += engine_verdict == gold_verdict
    if gold_verdict in GAP_VERDICTS:
        counts["gaps"] += 1
        flagged = engine_verdict not in (None, "satisfied")
        counts["detected"] += flagged
        counts["leaked"] += engine_verdict == "satisfied" and not engine["bulk_exclude_reasons"]
    if gold_verdict == "satisfied":
        counts["satisfied"] += 1
        counts["overcheck"] += engine_verdict not in (None, "satisfied")
    if gold_verdict == "partial":
        counts["partial"] += 1
        counts["partial_hit"] += engine_verdict == "partial"
        if engine_verdict == "partial":
            gold_reasons, engine_reasons = set(label.get("reasons", [])), engine["reasons"]
            union = gold_reasons | engine_reasons
            jaccards.append(len(gold_reasons & engine_reasons) / len(union) if union else 1.0)
