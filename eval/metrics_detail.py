"""부분 검증의 세부 지표: 이유 정확도와 빠진 조건 정확도 (정답셋-모양 7절).

둘 다 "정답과 엔진이 모두 부분 검증"인 요구만 본다. 판정 자체가 다르면 이유·빠진 조건을
비교하는 뜻이 없고, 그 실수는 부분 검증 탐지율이 이미 센다.
"""

from collections import defaultdict

from eval import codes
from eval.normalize import condition_signature
from eval.stats import make_metric


def _both_partial(pairs):
    return [(gold, engine) for gold, engine in pairs
            if gold["verdict"] == codes.PARTIAL and engine["verdict"] == codes.PARTIAL]


def jaccard(left, right):
    """겹친 개수 ÷ 합친 개수. 둘 다 비었으면 완전 일치로 1."""
    left, right = set(left), set(right)
    union = left | right
    return 1.0 if not union else len(left & right) / len(union)


def reason_metrics(pairs):
    """이유 정확도(Jaccard 평균)와 이유 코드별 정밀도·검출률."""
    both = _both_partial(pairs)
    jaccard_items, inclusion_items = defaultdict(list), defaultdict(list)
    for gold, engine in both:
        jaccard_items[gold["case_id"]].append((jaccard(gold["reasons"], engine["reasons"]), 1))
        # 채점 규칙 3(11/25): 정답 이유를 엔진이 모두 냈는가(포함 여부) + 집합 일치도(Jaccard)
        inclusion_items[gold["case_id"]].append((int(set(gold["reasons"]) <= set(engine["reasons"])), 1))
    metrics = [
        make_metric("reason_accuracy", "이유 정확도", jaccard_items, kind="mean"),
        make_metric("reason_inclusion", "이유 포함률", inclusion_items),
    ]

    seen_codes = {reason for gold, engine in both for reason in gold["reasons"] + engine["reasons"]}
    ordered_codes = [code for code in codes.PARTIAL_REASONS] + sorted(seen_codes - set(codes.PARTIAL_REASONS))
    per_reason = []
    for code in ordered_codes:
        precision_items, recall_items = defaultdict(list), defaultdict(list)
        for gold, engine in both:
            in_gold, in_engine = code in gold["reasons"], code in engine["reasons"]
            if in_engine:
                precision_items[gold["case_id"]].append((int(in_gold), 1))
            if in_gold:
                recall_items[gold["case_id"]].append((int(in_engine), 1))
        label = f"{code} ({codes.REASON_KO.get(code, code)})"
        per_reason.append(make_metric(f"reason_precision:{code}", f"이유 정밀도 · {label}", precision_items))
        per_reason.append(make_metric(f"reason_recall:{code}", f"이유 검출률 · {label}", recall_items))
    return {"metrics": metrics, "per_reason": per_reason}


def condition_metrics(pairs):
    """빠진 조건 정확도: 요구 단위 완전 일치율 + 조건 단위 정밀도·검출률.

    비교 기준은 조건 키와 빠진 끝(하한·상한, 경계 포함 여부)·값·항목이다(normalize.condition_signature).
    검증 방법 불일치처럼 빠진 조건이 원래 비어 있는 요구는, 엔진도 비워 두면 일치로 센다.
    """
    exact, precision, recall = defaultdict(list), defaultdict(list), defaultdict(list)
    for gold, engine in _both_partial(pairs):
        gold_set = {condition_signature(cond) for cond in gold["missing_conditions"]}
        engine_set = {condition_signature(cond) for cond in engine["missing_conditions"]}
        case_id = gold["case_id"]
        exact[case_id].append((int(gold_set == engine_set), 1))
        if engine_set:
            precision[case_id].append((len(gold_set & engine_set), len(engine_set)))
        if gold_set:
            recall[case_id].append((len(gold_set & engine_set), len(gold_set)))
    return [
        make_metric("missing_condition_accuracy", "빠진 조건 정확도", exact),
        make_metric("missing_condition_precision", "빠진 조건 정밀도(조건 단위)", precision),
        make_metric("missing_condition_recall", "빠진 조건 검출률(조건 단위)", recall),
    ]
