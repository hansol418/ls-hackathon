"""정답 ↔ 엔진 짝짓기와 채점 지표 (정답셋-모양 6·7절).

판정·짝 지표는 엔진이 뽑은(원문 위치가 맞는) 요구만 대상으로 한다. 뽑지 못한 요구는
요구 추출률에서 따로 센다. 그래서 미검률 = 1 − 검출률이 그대로 성립한다.
"""

from collections import defaultdict

from eval import codes, normalize
from eval.metrics_detail import condition_metrics, reason_metrics
from eval.stats import cohen_kappa, make_metric
from eval.threshold import threshold_table


def worst_verdict(verdicts):
    """누락 > 부분 검증 > 확인 필요 > 충족 순으로 가장 나쁜 판정."""
    return max(verdicts, key=lambda verdict: codes.VERDICT_SEVERITY[verdict])


def aggregate_split(records):
    """같은 원문 위치에서 나온 엔진 요구(R-5a, R-5b…)를 하나로 모은다(6절 2번)."""
    best_confidence = {}
    for record in records:
        for test_id, confidence in record["candidates"]:
            best_confidence[test_id] = max(confidence, best_confidence.get(test_id, confidence))
    candidates = sorted(best_confidence.items(), key=lambda entry: -entry[1])
    # 일괄 확정은 조각마다 따로 일어난다. 충족 조각 중 하나라도 제외 사유가 빈 목록이면
    # 그 조각은 연구원 확인 없이 확정될 수 있다(유출 후보)
    satisfied_parts = [record for record in records if record["verdict"] == codes.SATISFIED]
    bulk_eligible_part = any(record["bulk_exclude_reasons"] == [] for record in satisfied_parts)
    bulk_unknown = (not bulk_eligible_part
                    and any(record["bulk_exclude_reasons"] is None for record in satisfied_parts))
    all_parts_excluded = bool(satisfied_parts) and all(
        set(record["bulk_exclude_reasons"] or []) - {codes.CONFIDENCE_BELOW_THRESHOLD} for record in satisfied_parts)
    return {
        "case_id": records[0]["case_id"],
        "requirement_ids": [record["requirement_id"] for record in records],
        "verdict": worst_verdict([record["verdict"] for record in records]),
        "reasons": sorted({reason for record in records for reason in record["reasons"]}),
        "missing_conditions": [cond for record in records for cond in record["missing_conditions"]],
        "candidates": candidates,
        "matches": sorted({test_id for record in records for test_id in record["matches"]}),
        "bulk_exclude_reasons": sorted({code for record in records for code in (record["bulk_exclude_reasons"] or [])}),
        "bulk_eligible_part": bulk_eligible_part,
        "bulk_unknown": bulk_unknown,
        "all_parts_excluded_wo_confidence": all_parts_excluded,
        "bulk_parts": [_bulk_part(record) for record in satisfied_parts],
    }


def _bulk_part(record):
    """충족 조각 하나의 일괄 확정 판단 재료: (제외 사유 칸이 있나, 확신도 말고 다른 사유가 있나, 고른 짝의 최저 확신도)."""
    reasons = record["bulk_exclude_reasons"]
    scores = dict(record["candidates"])
    used = [scores[test_id] for test_id in record["matches"] if test_id in scores]
    other = bool(set(reasons or []) - {codes.CONFIDENCE_BELOW_THRESHOLD})
    return reasons is not None, other, (min(used) if used else None)


def _case_resolver(gold_labels, engine_records):
    """엔진 출력에 검토 건 ID가 없을 때, 정답 쪽 검토 건이 하나뿐이면 그 ID를 쓴다."""
    gold_cases = {label["case_id"] for label in gold_labels}
    engine_has_case = any(record["case_id"] for record in engine_records)
    if engine_has_case or not engine_records:
        return lambda case_id: case_id
    if len(gold_cases) > 1:
        raise ValueError(
            f"엔진 출력에 case_id가 없는데 정답에는 검토 건이 {len(gold_cases)}개입니다. "
            "엔진 출력의 각 요구에 case_id를 넣거나 검토 건별로 따로 채점하세요"
        )
    only_case = next(iter(gold_cases), "")
    return lambda case_id: case_id or only_case


def join(gold_labels, engine_records):
    """정답과 엔진 출력을 원문 위치로 짝짓는다. 연구원 추가(origin manual) 요구는 양쪽에서 뺀다."""
    gold_ai = [label for label in gold_labels if label.get("origin") != codes.MANUAL_ORIGIN]
    engine_ai = [record for record in engine_records if record.get("origin") != codes.MANUAL_ORIGIN]
    resolve_case = _case_resolver(gold_ai, engine_ai)
    gold_by_key = {}
    for label in gold_ai:
        key = normalize.location_key(label["source"], label["case_id"])
        if key is None:
            raise ValueError(f"정답 {label['requirement_id']}에 원문 위치(document_id + section/page/cell)가 없습니다")
        if key in gold_by_key:
            raise ValueError(f"정답 {label['requirement_id']}와 {gold_by_key[key]['requirement_id']}의 원문 위치가 같습니다: {key}")
        gold_by_key[key] = label
    engine_by_key, unlocated = defaultdict(list), []
    for record in engine_ai:
        key = normalize.location_key(record["source"], resolve_case(record["case_id"]))
        (engine_by_key[key].append(record) if key else unlocated.append(record))
    pairs = [(gold_by_key[key], aggregate_split(engine_by_key[key])) for key in gold_by_key if key in engine_by_key]
    return {
        "pairs": pairs,
        "not_extracted": [gold_by_key[key] for key in gold_by_key if key not in engine_by_key],
        "spurious": [aggregate_split(records) for key, records in engine_by_key.items() if key not in gold_by_key],
        "unlocated": unlocated,
        "manual_excluded": (len(gold_labels) - len(gold_ai), len(engine_records) - len(engine_ai)),
    }


def _by_case(pairs, item_of):
    """item_of(정답, 엔진)이 None이 아닌 항목만 검토 건별로 모은다."""
    groups = defaultdict(list)
    for gold, engine in pairs:
        item = item_of(gold, engine)
        if item is not None:
            groups[gold["case_id"]].append(item)
    return groups


def extraction_metrics(joined):
    groups = defaultdict(list)
    for gold, _ in joined["pairs"]:
        groups[gold["case_id"]].append((1, 1))
    for gold in joined["not_extracted"]:
        groups[gold["case_id"]].append((0, 1))
    return [make_metric("extraction_rate", "요구 추출률", groups)]


def matching_metrics(pairs, k_values=(1, 3)):
    metrics = []
    for k in k_values:
        def hit_at_k(gold, engine, k=k):
            if not gold["match_ids"]:
                return None
            top_ids = {test_id for test_id, _ in engine["candidates"][:k]}
            return (int(bool(top_ids & set(gold["match_ids"]))), 1)
        metrics.append(make_metric(f"match_hit_at_{k}", f"짝 적중률@{k}", _by_case(pairs, hit_at_k)))

    def precision(gold, engine):
        chosen = set(engine["matches"])
        return (len(chosen & set(gold["match_ids"])), len(chosen)) if chosen else None

    def hard_negative(gold, engine):
        chosen = set(engine["matches"])
        return (len(chosen & set(gold["hard_negatives"])), len(chosen)) if chosen else None

    metrics.append(make_metric("match_precision", "짝 정밀도", _by_case(pairs, precision)))
    metrics.append(make_metric("hard_negative_rate", "착각 짝 비율", _by_case(pairs, hard_negative)))
    return metrics


def _is_gap(verdict):
    return verdict in (codes.PARTIAL, codes.MISSING)


def _escaped(gold, engine):
    """유출 = 검증 갭 ∧ 엔진 충족 ∧ 일괄 확정 대상인 충족 조각이 있음."""
    return _is_gap(gold["verdict"]) and engine["verdict"] == codes.SATISFIED and engine["bulk_eligible_part"]


def _with_unextracted_gaps(groups, not_extracted, item):
    """엔진이 뽑지 못한 검증 갭을 검출 실패로 더한다(한솔 결정 11/25: 검출률 분모에 넣기)."""
    for gold in not_extracted:
        if _is_gap(gold["verdict"]):
            groups[gold["case_id"]].append(item)
    return groups


def verdict_metrics(pairs, not_extracted=()):
    def detected(gold, engine):
        return (int(engine["verdict"] != codes.SATISFIED), 1) if _is_gap(gold["verdict"]) else None

    def missed(gold, engine):
        return (int(engine["verdict"] == codes.SATISFIED), 1) if _is_gap(gold["verdict"]) else None

    def false_call(gold, engine):
        return (int(engine["verdict"] != codes.SATISFIED), 1) if gold["verdict"] == codes.SATISFIED else None

    def escape(gold, engine):
        if not _is_gap(gold["verdict"]):
            return None
        if engine["verdict"] == codes.SATISFIED and engine["bulk_unknown"]:
            return None  # 제외 사유 칸이 없어 일괄 확정 대상인지 모른다 → result["escape_unknown"]
        return (int(_escaped(gold, engine)), 1)

    def partial_hit(gold, engine):
        return (int(engine["verdict"] == codes.PARTIAL), 1) if gold["verdict"] == codes.PARTIAL else None

    return [
        make_metric("detection_rate", "검출률",
                    _with_unextracted_gaps(_by_case(pairs, detected), not_extracted, (0, 1))),
        make_metric("miss_rate", "미검률",
                    _with_unextracted_gaps(_by_case(pairs, missed), not_extracted, (1, 1))),
        make_metric("false_call_rate", "과검률", _by_case(pairs, false_call)),
        make_metric("needs_review_rate", "확인 필요 비율",
                    _by_case(pairs, lambda g, e: (int(e["verdict"] == codes.NEEDS_REVIEW), 1))),
        make_metric("verdict_agreement", "판정 일치율",
                    _by_case(pairs, lambda g, e: (int(g["verdict"] == e["verdict"]), 1))),
        make_metric("partial_detection_rate", "부분 검증 탐지율", _by_case(pairs, partial_hit)),
        make_metric("escape_rate", "유출", _by_case(pairs, escape)),
    ]


def bulk_exclusion_metrics(pairs):
    """정답이 충족이고 일괄 제외 여부가 적힌 요구 중, 엔진도 충족을 낸 것만 본다.

    엔진이 충족이 아니면 어차피 일괄 확정 대상이 아니라 제외 표시가 의미 없다.
    짝 확신도 사유는 정답에 없는 엔진 값이라 엔진 쪽에서도 빼고 비교한다.
    """
    def agrees(gold, engine):
        if gold["bulk_should_exclude"] is None or engine["verdict"] != codes.SATISFIED:
            return None
        if engine["bulk_unknown"]:
            return None
        # 쪼갠 요구는 충족 조각이 모두 제외돼야 "엔진이 제외했다"로 본다
        return (int(engine["all_parts_excluded_wo_confidence"] == gold["bulk_should_exclude"]), 1)

    return [make_metric("bulk_exclusion_accuracy", "일괄 제외 정확도", _by_case(pairs, agrees))]


def confusion_matrix(pairs):
    matrix = {gold: {pred: 0 for pred in codes.VERDICTS} for gold in codes.VERDICTS}
    for gold, engine in pairs:
        matrix[gold["verdict"]][engine["verdict"]] += 1
    return matrix


def has_edge_case(gold, code):
    """정답의 한도 사례 표시(gold.json 목록 / 엑셀 "S2,S9" 글자)에 code가 있는지."""
    edge = gold.get("edge_case") or []
    items = edge.split(",") if isinstance(edge, str) else edge
    return code in {item.strip() for item in items}


def s9_view(joined):
    """S9(규격 코드만) 요구를 따로 본다(한솔 결정 11/25). 엔진 1차는 기준표를 안 써서 확인 필요(값 없음)를 낸다."""
    pairs = [(g, e) for g, e in joined["pairs"] if has_edge_case(g, "S9")]
    rest = [(g, e) for g, e in joined["pairs"] if not has_edge_case(g, "S9")]
    rest_missed = [g for g in joined["not_extracted"] if not has_edge_case(g, "S9")]
    return {"pairs": pairs, "metrics_without": verdict_metrics(rest, rest_missed)}


def score(gold_labels, engine_records, k_values=(1, 3)):
    """정답 라벨과 엔진 출력(normalize 된 dict 목록)을 채점해 결과 dict를 돌려준다."""
    joined = join(gold_labels, engine_records)
    pairs = joined["pairs"]
    matrix = confusion_matrix(pairs)
    reason_summary = reason_metrics(pairs)
    metrics = (
        extraction_metrics(joined)
        + matching_metrics(pairs, k_values)
        + verdict_metrics(pairs, joined["not_extracted"])
        + reason_summary["metrics"]
        + condition_metrics(pairs)
        + bulk_exclusion_metrics(pairs)
    )
    return {
        "metrics": metrics,
        "per_reason": reason_summary["per_reason"],
        "confusion": matrix,
        "kappa": cohen_kappa(matrix, codes.VERDICTS),
        "escape_count": sum(1 for g, e in pairs if _escaped(g, e)),
        "escape_unknown": [(g, e) for g, e in pairs if _is_gap(g["verdict"]) and e["verdict"] == codes.SATISFIED
                           and e["bulk_unknown"]],
        "gold_needs_review": [(g, e) for g, e in pairs if g["verdict"] == codes.NEEDS_REVIEW],
        "edge_cases": [(g, e) for g, e in pairs if g.get("edge_case")],
        "s9": s9_view(joined),
        "threshold_table": threshold_table(pairs),
        "joined": joined,
    }


def metric_by_key(result, key):
    """score() 결과에서 지표 하나를 키로 꺼낸다."""
    for metric in result["metrics"] + result["per_reason"]:
        if metric["key"] == key:
            return metric
    raise KeyError(f"지표 '{key}'가 결과에 없습니다")
