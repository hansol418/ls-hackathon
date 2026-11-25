"""결과물의 업무 규칙(Spec-outputs FR-301~305·307, SC-301~303). DB 없이 스냅숏 값으로 본다."""

from engine.usecases.outputs import (
    CaseSnapshot,
    ConfirmationRow,
    MatchRow,
    RequirementRow,
    TestRow,
    VerdictRow,
    build_outputs,
)

RUN_AT = "2026-11-25T10:00:00+00:00"


def requirement(code, row=None, excluded=False, superseded=False):
    return RequirementRow(row or f"r-{code}", code, f"{code} text", "electrical", {"document_id": "SPEC", "section": code},
                          excluded, superseded)


def verdict(code, value, reasons=(), missing=(), supplementary=(), used=()):
    return VerdictRow(f"r-{code}", value, tuple(reasons), tuple(missing), f"{code} 설명", f"{code} 위험", tuple(supplementary), tuple(used))


def confirmation(code, kind, at, value=None, reasons=(), missing=(), reuse=None):
    return ConfirmationRow(f"r-{code}", kind, value, tuple(reasons), tuple(missing), reuse, "연구원 김", at)


def snapshot(requirements, verdicts, confirmations=(), kind="carry_over", matches=()):
    tests = (TestRow("t-1", "DV-01", "DV-01 row", {"document_id": "DVPR", "row": 8}),)
    return CaseSnapshot("case-1", "EV 릴레이 C사", kind, RUN_AT, tuple(requirements), tests, tuple(verdicts),
                        tuple(matches), tuple(confirmations))


MISSING_TEMP = {"key": "temperature", "min": -40, "min_inclusive": True, "max": -30, "max_inclusive": False, "unit": "degC"}
SUPPLEMENT = {"key": "duration", "min": 24, "max": 24, "unit": "h", "items": [], "value": None}


def rows_by_code(outputs):
    return {row.code: row for row in outputs.matrix}


# ---- 현재 판정 (FR-301) ----
def test_ai_verdict_is_current_when_nothing_is_confirmed():
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "partial", ["condition_subset"])]))
    row = rows_by_code(out)["R-001"]
    assert (row.verdict, row.reasons, row.confirmed) == ("partial", ("condition_subset",), False)


def test_confirmed_value_wins_over_ai():
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "needs_review", ["value_missing"])],
                                 [confirmation("R-001", "verdict_confirmed", "2026-11-25T11:00:00+00:00", "partial",
                                               ["below_criteria"], [MISSING_TEMP])]))
    row = rows_by_code(out)["R-001"]
    assert (row.verdict, row.reasons, row.missing, row.confirmed) == ("partial", ("below_criteria",), (MISSING_TEMP,), True)
    assert (row.confirmed_by, row.confirmed_at) == ("연구원 김", "2026-11-25T11:00:00+00:00")


def test_reopened_after_confirmation_goes_back_to_ai_until_confirmed_again():
    confirmations = [confirmation("R-001", "verdict_confirmed", "2026-11-25T11:00:00+00:00", "satisfied"),
                     confirmation("R-001", "reopened", "2026-11-25T12:00:00+00:00")]
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "partial", ["condition_subset"])], confirmations))
    assert (rows_by_code(out)["R-001"].verdict, rows_by_code(out)["R-001"].confirmed) == ("partial", False)
    confirmations.append(confirmation("R-001", "verdict_confirmed", "2026-11-25T13:00:00+00:00", "missing"))
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "partial", ["condition_subset"])], confirmations))
    assert (rows_by_code(out)["R-001"].verdict, rows_by_code(out)["R-001"].confirmed) == ("missing", True)


def test_excluded_and_superseded_requirements_are_left_out_and_rows_are_in_code_order():
    requirements = [requirement("R-002"), requirement("R-001"), requirement("R-003", excluded=True),
                    requirement("R-004", superseded=True)]
    verdicts = [verdict(code, "satisfied") for code in ("R-001", "R-002", "R-003", "R-004")]
    assert [row.code for row in build_outputs(snapshot(requirements, verdicts)).matrix] == ["R-001", "R-002"]


def test_matched_tests_are_listed_by_code():
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "satisfied", used=["DV-01"])],
                                 matches=[MatchRow("r-R-001", "t-1", 0.9)]))
    assert rows_by_code(out)["R-001"].tests == ("DV-01",)


# ---- 재사용 인정 (FR-302) ----
def test_reuse_is_last_record_after_the_latest_run():
    confirmations = [confirmation("R-001", "verdict_confirmed", "2026-11-25T11:00:00+00:00", "satisfied"),
                     confirmation("R-001", "reuse_recorded", "2026-11-25T09:00:00+00:00", reuse="rejected"),  # 실행 전: 무시
                     confirmation("R-001", "reuse_recorded", "2026-11-25T11:30:00+00:00", reuse="negotiating"),
                     confirmation("R-001", "reuse_recorded", "2026-11-25T12:00:00+00:00", reuse="accepted")]
    out = build_outputs(snapshot([requirement("R-001"), requirement("R-002")],
                                 [verdict("R-001", "satisfied"), verdict("R-002", "satisfied")], confirmations))
    assert rows_by_code(out)["R-001"].reuse == "accepted"
    assert rows_by_code(out)["R-002"].reuse == "unrecorded"
    assert out.unrecorded_reuse == 1


def test_same_project_has_no_reuse_column():
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "satisfied")], kind="same_project"))
    assert rows_by_code(out)["R-001"].reuse is None and out.unrecorded_reuse == 0


# ---- DR 요약 (FR-304) ----
def test_dr_summary_keeps_only_partial_and_missing_with_counts():
    verdicts = [verdict("R-001", "satisfied"), verdict("R-002", "partial", ["below_criteria"], [MISSING_TEMP]),
                verdict("R-003", "missing"), verdict("R-004", "needs_review", ["value_missing"])]
    out = build_outputs(snapshot([requirement(c) for c in ("R-001", "R-002", "R-003", "R-004")], verdicts))
    assert [item.code for item in out.dr_items] == ["R-002", "R-003"]
    assert out.counts == {"satisfied": 1, "partial": 1, "missing": 1, "needs_review": 1}
    assert out.dr_items[0].risk == "R-002 위험"


def test_no_gap_means_empty_summary_and_plan():
    out = build_outputs(snapshot([requirement("R-001")], [verdict("R-001", "satisfied")]))
    assert out.dr_items == () and out.plan == ()


# ---- 보완 시험 계획 초안 (FR-305) ----
def test_plan_rows_use_only_missing_conditions_and_supplementary_candidates():
    verdicts = [verdict("R-002", "partial", ["below_criteria"], [MISSING_TEMP], [SUPPLEMENT, {**SUPPLEMENT, "key": "temperature"}]),
                verdict("R-003", "missing")]
    out = build_outputs(snapshot([requirement("R-002"), requirement("R-003")], verdicts))
    first, second = out.plan
    assert (first.draft_id, first.requirement_code, first.status) == ("ST-001", "R-002", "초안")
    assert [c["key"] for c in first.conditions] == ["temperature", "duration"]  # 빠진 조건 먼저, 같은 키는 한 번
    assert first.conditions[0] == MISSING_TEMP
    assert (second.draft_id, second.conditions) == ("ST-002", ())  # 누락이면 시험 전체가 필요, 조건은 지어내지 않음


def test_plan_uses_confirmed_missing_conditions_when_confirmed():
    confirmed_gap = {**MISSING_TEMP, "max": -35}
    out = build_outputs(snapshot([requirement("R-002")], [verdict("R-002", "partial", [], [MISSING_TEMP])],
                                 [confirmation("R-002", "verdict_confirmed", "2026-11-25T11:00:00+00:00", "partial",
                                               ["condition_subset"], [confirmed_gap])]))
    assert out.plan[0].conditions[0] == confirmed_gap


def test_requirement_without_ai_verdict_is_shown_as_not_judged():
    out = build_outputs(snapshot([requirement("R-001")], []))
    assert rows_by_code(out)["R-001"].verdict == "not_judged"
