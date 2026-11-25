"""짝 확신도 기준값별 일괄 확정 표 (한솔 결정 B1: 0.8은 잠정, 첫 채점 때 기준값별 표).

엔진은 충족이면서 고른 짝의 최저 확신도가 기준값보다 낮으면 `confidence_below_threshold`로 일괄 확정에서 뺀다.
같은 엔진 출력에서 기준값만 바꿨을 때, 일괄 확정 대상이 되는 요구가 정답으로 보면 무엇인지 센다.
- 자동화율 = 정답 충족 중 일괄 확정 대상이 된 비율(연구원이 하나씩 안 봐도 되는 몫)
- 유출 = 검증 갭인데 일괄 확정 대상이 된 수(놓치면 안 되는 몫)
확신도가 없는 조각(후보에 확신도 칸이 없음)은 엔진처럼 기준값과 상관없이 대상으로 본다.
"""

from eval import codes

DEFAULT_THRESHOLDS = (0.5, 0.6, 0.7, 0.8, 0.9)


def bulk_eligible_at(engine, threshold):
    """기준값 threshold에서 이 요구의 충족 조각 중 하나라도 일괄 확정 대상이 되나. 사유 칸이 없으면 None."""
    if engine["verdict"] != codes.SATISFIED:
        return False
    parts = engine.get("bulk_parts") or []
    known = [part for part in parts if part[0]]
    if not known:
        return None if parts else False
    return any(not other and (confidence is None or confidence >= threshold) for _, other, confidence in known)


def threshold_table(pairs, thresholds=DEFAULT_THRESHOLDS):
    """기준값마다 {기준값, 대상 수, 자동화(정답 충족 중 대상), 유출(검증 갭 중 대상), 정답 확인 필요 중 대상, 모름}."""
    gold_satisfied = sum(1 for gold, _ in pairs if gold["verdict"] == codes.SATISFIED)
    gold_gaps = sum(1 for gold, _ in pairs if gold["verdict"] in (codes.PARTIAL, codes.MISSING))
    rows = []
    for threshold in thresholds:
        counts = {"threshold": threshold, "eligible": 0, "auto": 0, "escape": 0, "needs_review": 0, "unknown": 0,
                  "gold_satisfied": gold_satisfied, "gold_gaps": gold_gaps}
        for gold, engine in pairs:
            eligible = bulk_eligible_at(engine, threshold)
            if eligible is None:
                counts["unknown"] += 1
            elif eligible:
                counts["eligible"] += 1
                key = {codes.SATISFIED: "auto", codes.NEEDS_REVIEW: "needs_review"}.get(gold["verdict"], "escape")
                counts[key] += 1
        rows.append(counts)
    return rows
