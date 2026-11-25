"""채점 지표(Spec FR-053·054, SC-004). 손으로 계산한 값과 비교한다."""

import json
from pathlib import Path

import pytest

from eval.metrics import score_case, wilson
from eval.rules_baseline import build_results
from eval.score import main as score_main

EV_DIR = Path(__file__).parent / "fixtures" / "dev" / "ev-relay"


def src(section):
    return {"document_id": "D-REQ", "section": section}


GOLD_REQUIREMENTS = [
    {"requirement_id": "R1", "source": src("1"), "conditions": [{"key": "cycles", "min": 30}]},
    {"requirement_id": "R2", "source": src("2"), "conditions": [{"key": "cycles", "min": 30}]},
    {"requirement_id": "R3", "source": src("3"), "conditions": [{"key": "temperature", "min": -40, "max": 85, "unit": "degC"}]},
    {"requirement_id": "R4", "source": src("4"), "conditions": [{"key": "cycles", "min": 10}]},
]
GOLD_LABELS = [
    {"requirement_id": "R1", "match": {"test_item_ids": ["T1"]}, "verdict": "satisfied", "reasons": []},
    {"requirement_id": "R2", "match": {"test_item_ids": ["T2"]}, "verdict": "partial", "reasons": ["below_criteria"]},
    {"requirement_id": "R3", "match": {"test_item_ids": []}, "verdict": "missing", "reasons": []},
    {"requirement_id": "R4", "match": {"test_item_ids": ["T4"]}, "verdict": "satisfied", "reasons": []},
]


def engine_result():
    return {
        "requirements": [
            {"requirement_id": "E1", "origin": "ai", "source": src("1"), "conditions": [{"key": "cycles", "min": 30}]},
            {"requirement_id": "E2", "origin": "ai", "source": src("2"), "conditions": [{"key": "cycles", "min": 20}]},
            {"requirement_id": "E3", "origin": "ai", "source": src("3"), "conditions": [{"key": "temperature", "min": -40, "max": 85, "unit": "degC"}]},
            {"requirement_id": "E4", "origin": "ai", "source": src("4"), "conditions": [{"key": "cycles", "min": 10}]},
            {"requirement_id": "E9", "origin": "ai", "source": src("9"), "conditions": []},
        ],
        "verdicts": [
            _v("E1", "satisfied", candidates=[("T1", 0.9), ("T2", 0.3)]),
            _v("E2", "satisfied", candidates=[("T9", 0.6), ("T2", 0.55)]),
            _v("E3", "missing"),
            _v("E4", "partial", ["below_criteria"], candidates=[("T4", 0.95)]),
            _v("E9", "satisfied"),
        ],
    }


def _v(rid, verdict, reasons=(), candidates=(), bulk=()):
    return {
        "requirement_id": rid,
        "verdict": verdict,
        "reasons": list(reasons),
        "candidates": [{"test_item_id": t, "confidence": c} for t, c in candidates],
        "bulk_exclude_reasons": list(bulk),
    }


@pytest.fixture
def scores():
    return score_case(GOLD_REQUIREMENTS, GOLD_LABELS, engine_result())


def test_detection_overcheck_and_miss(scores):
    assert (scores["detection_rate"].numerator, scores["detection_rate"].denominator) == (1, 2)
    assert (scores["overcheck_rate"].numerator, scores["overcheck_rate"].denominator) == (1, 2)
    assert scores["miss_rate"].value == pytest.approx(0.5)


def test_leak_counts_gap_called_satisfied_and_bulk_eligible(scores):
    assert (scores["leak"].numerator, scores["leak"].denominator) == (1, 2)


def test_leak_not_counted_when_bulk_excluded():
    result = engine_result()
    result["verdicts"][1]["bulk_exclude_reasons"] = ["confidence_below_threshold"]
    assert score_case(GOLD_REQUIREMENTS, GOLD_LABELS, result)["leak"].numerator == 0


def test_agreement_and_partial_detection(scores):
    assert (scores["verdict_agreement"].numerator, scores["verdict_agreement"].denominator) == (2, 4)
    assert (scores["partial_detection"].numerator, scores["partial_detection"].denominator) == (0, 1)


def test_extraction_and_condition_accuracy(scores):
    assert (scores["requirement_extraction"].numerator, scores["requirement_extraction"].denominator) == (4, 4)
    assert scores["extra_requirements"] == 1
    assert (scores["condition_accuracy"].numerator, scores["condition_accuracy"].denominator) == (3, 4)


def test_match_at_k(scores):
    assert (scores["match_at_1"].numerator, scores["match_at_1"].denominator) == (2, 3)
    assert scores["match_at_3"].numerator == 3


def test_needs_review_rate_and_reason_accuracy_without_cases(scores):
    assert scores["needs_review_rate"].numerator == 0
    assert scores["reason_accuracy"].count == 0
    assert scores["reason_accuracy"].value is None


def test_split_requirement_takes_worst_verdict_and_union_of_reasons():
    result = engine_result()
    result["requirements"].append({"requirement_id": "E2b", "origin": "ai", "source": src("2"), "conditions": []})
    result["verdicts"].append(_v("E2b", "partial", ["below_criteria", "insufficient_samples"]))
    scores = score_case(GOLD_REQUIREMENTS, GOLD_LABELS, result)
    assert scores["partial_detection"].numerator == 1
    assert scores["reason_accuracy"].value == pytest.approx(0.5)


def test_manual_requirements_are_left_out():
    result = engine_result()
    result["requirements"][0]["origin"] = "manual"
    scores = score_case(GOLD_REQUIREMENTS, GOLD_LABELS, result)
    assert scores["requirement_extraction"].numerator == 3


def test_wilson_interval_for_one_of_two():
    low, high = wilson(1, 2)
    assert (low, high) == (pytest.approx(0.0945, abs=1e-3), pytest.approx(0.9055, abs=1e-3))


def test_wilson_with_zero_denominator_is_empty():
    assert wilson(0, 0) == (None, None)


def test_rules_baseline_on_ev_relay_agrees_with_every_answer():
    results = build_results(EV_DIR)
    gold = json.loads((EV_DIR / "gold.json").read_text(encoding="utf-8"))["labels"]
    requirements = json.loads((EV_DIR / "requirements.json").read_text(encoding="utf-8"))
    scores = score_case(requirements, gold, results)
    assert scores["verdict_agreement"].numerator == 11
    # 정답이 확인 필요인 내전압(G-05)은 검증 갭에서 빼고 따로 본다(정답셋-모양 7절)
    assert scores["detection_rate"].numerator == scores["detection_rate"].denominator == 5


def test_score_command_prints_table(tmp_path, capsys):
    results_path = tmp_path / "results.json"
    results_path.write_text(json.dumps(build_results(EV_DIR), ensure_ascii=False), encoding="utf-8")
    exit_code = score_main(["--case", str(EV_DIR), "--results", str(results_path)])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "검출률" in out and "과검률" in out and "유출" in out
    assert "5/5" in out


def test_engine_test_item_ids_are_joined_to_gold_by_source_location():
    """엔진은 시험 항목에 T-001처럼 새 번호를 붙이므로, 짝 채점도 원문 위치로 정답 번호(DV-01)에 잇는다."""
    gold_tests = [{"test_item_id": "DV-01", "source": {"document_id": "D-T", "sheet": "DVP&R", "row": 7}},
                  {"test_item_id": "DV-02", "source": {"document_id": "D-T", "sheet": "DVP&R", "row": 8}}]
    result = engine_result()
    result["test_items"] = [{"test_item_id": "T-001", "source": {"document_id": "D-T", "sheet": "DVP&R", "row": 7}},
                            {"test_item_id": "T-002", "source": {"document_id": "D-T", "sheet": "DVP&R", "row": 8}}]
    result["verdicts"][0]["candidates"] = [{"test_item_id": "T-001", "confidence": 0.9}]
    labels = [dict(label) for label in GOLD_LABELS]
    labels[0] = {**labels[0], "match": {"test_item_ids": ["DV-01"]}}
    without_join = score_case(GOLD_REQUIREMENTS, labels, result)
    with_join = score_case(GOLD_REQUIREMENTS, labels, result, gold_tests)
    # R1의 짝(T-001 = DV-01)이 이어지면서 1개 더 맞는다. R4(T4)는 원래부터 맞다.
    assert (without_join["match_at_1"].numerator, with_join["match_at_1"].numerator) == (1, 2)


# 조건 정확도는 표기가 아니라 뜻으로 비교한다(실제 Claude 결과에서 나온 차이, 2026-11-25)
@pytest.mark.parametrize(
    ("gold", "engine"),
    [
        ({"key": "temperature", "min": -40, "max": -40, "unit": "degC"}, {"key": "temperature", "min": -40, "max": None, "unit": "°C"}),
        ({"key": "cycles", "min": 30, "unit": "count"}, {"key": "cycles", "min": 30.0, "unit": None}),
        ({"key": "insulation_resistance", "min": 100, "unit": "MΩ"}, {"key": "insulation_resistance", "min": 0.1, "unit": "GΩ"}),
        ({"key": "applied_voltage", "min": 1000, "unit": "V"}, {"key": "applied_voltage", "min": 1000, "unit": "VDC"}),
        ({"key": "axes", "items": ["X", "Y"]}, {"key": "axes", "items": ["+X", "-X", "Y"]}),
    ],
)
def test_condition_accuracy_compares_meaning_not_notation(gold, engine):
    scores = _one_condition_case(gold, engine)
    assert scores["condition_accuracy"].numerator == 1


@pytest.mark.parametrize(
    ("gold", "engine"),
    [
        ({"key": "applied_voltage", "min": 3000, "unit": "Vrms"}, {"key": "applied_voltage", "min": 3000, "unit": "VDC"}),
        ({"key": "cycles", "min": 30}, {"key": "cycles", "min": 15}),
        ({"key": "leakage_current", "max": 10, "unit": "mA"}, {"key": "leakage_current", "min": 10, "unit": "mA"}),
    ],
)
def test_condition_accuracy_still_catches_real_differences(gold, engine):
    assert _one_condition_case(gold, engine)["condition_accuracy"].numerator == 0


def _one_condition_case(gold_condition, engine_condition):
    gold_requirements = [{"requirement_id": "R1", "source": src("1"), "conditions": [gold_condition]}]
    labels = [{"requirement_id": "R1", "match": {"test_item_ids": []}, "verdict": "missing", "reasons": []}]
    engine = {"requirements": [{"requirement_id": "E1", "source": src("1"), "conditions": [engine_condition]}],
              "verdicts": [_v("E1", "missing")]}
    return score_case(gold_requirements, labels, engine)
