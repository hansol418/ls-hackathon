"""실행 여러 번 묶기 시험 (시험용 세트 FROZEN.md 4절)."""

from eval.runs import render, summarize
from eval.scoring import score
from eval.tests.helpers import engine, gold


def gold_labels():
    return [gold("R1", "1", "satisfied"), gold("R2", "2", "partial", reasons=["below_criteria"]), gold("R3", "3", "missing")]


def run(r2_verdict, r3_verdict):
    return [
        engine("E1", "1", "satisfied", candidates=[("T1", 0.95)], matches=["T1"]),
        engine("E2", "2", r2_verdict, candidates=[("T2", 0.95)], matches=["T2"]),
        engine("E3", "3", r3_verdict),
    ]


def test_mean_and_range_over_runs():
    labels = gold_labels()
    results = [score(labels, run("partial", "missing")), score(labels, run("satisfied", "missing"))]
    summary = summarize(results)
    detection = summary["detection_rate"]
    assert detection["runs"] == [1.0, 0.5]
    assert (detection["mean"], detection["min"], detection["max"], detection["n"]) == (0.75, 0.5, 1.0, 2)
    assert summary["escape_count"]["runs"] == [0, 1]  # 두 번째 실행은 갭을 충족으로 내고 일괄 확정 대상이라 유출


def test_undefined_values_are_shown_but_not_averaged():
    labels = [gold("R1", "1", "satisfied")]  # 검증 갭이 없어 검출률이 정의되지 않는다
    summary = summarize([score(labels, [engine("E1", "1", "satisfied", candidates=[("T1", 0.9)], matches=["T1"])])])
    assert summary["detection_rate"]["runs"] == [None]
    assert summary["detection_rate"]["mean"] is None and summary["detection_rate"]["n"] == 0


def test_render_lists_every_run():
    labels = gold_labels()
    results = [score(labels, run("partial", "missing")) for _ in range(3)]
    text = render(summarize(results), ["a.json", "b.json", "c.json"], "gold")
    assert "| 실행 1 | 실행 2 | 실행 3 | 평균 | 최솟값~최댓값 |" in text
    assert "| 검출률 | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % ~ 100.0 % |" in text
