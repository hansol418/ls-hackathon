"""다시 분석(ERD 0009): 문서를 다시 읽지 않고 지금 요구사항·시험 항목으로 짝·판정·설명만 새 실행으로. DB·AI는 가짜."""

import pytest

from engine.domain.models import Condition, Requirement, TestItem
from engine.usecases.analyze import AnalysisFailed
from engine.usecases.case_outputs import NoAnalysisYet
from engine.usecases.case_ports import AnalysisExists, CaseNotFound, LiveInputs, SavedRows
from engine.usecases.ports import AiCallFailed, SourceLocation
from engine.usecases.reanalyze import reanalyze_and_save
from engine.usecases.records import RequirementRecord, TestItemRecord
from engine.usecases.save_analysis import analyze_and_save
from tests.test_save_analysis import FakeMatcher, FakeStore, deps

SOURCE = SourceLocation("D-REQ-A", section="4.1")
TEMP = (Condition("temperature", min=-40, max=85, unit="degC"),)
LIVE = LiveInputs(
    (RequirementRecord(Requirement("R-001", TEMP, "ai", "Operate -40..85 °C"), SOURCE, "environmental", "en"),
     RequirementRecord(Requirement("R-017", (), "manual", "연구원이 추가한 요구"), SOURCE, "", "")),
    (TestItemRecord(TestItem("T-01", TEMP, "pass", "온도 시험"), SourceLocation("D-DVPR-A", row=8)),),
    SavedRows({"R-001": "q1", "R-017": "q17"}, {"T-01": "t1"}),
)


class ReStore(FakeStore):
    def __init__(self, live: LiveInputs | None = LIVE, existing: str | None = None) -> None:
        super().__init__(existing)
        self.live = live

    def live_inputs(self, case_id):
        if self.live is None:
            raise NoAnalysisYet(case_id)
        self.calls.append("live_inputs")
        return self.live

    def discard_run(self, run_id):
        self.calls.append(f"discard_run:{run_id}")


def test_reuses_saved_requirements_and_tests_without_reading_documents():
    store = ReStore()
    outcome = reanalyze_and_save("case-1", "token-a", deps(store))
    assert store.calls == ["live_inputs", "start_run", "save_judgement:2", "save_explanations", "finish_run:succeeded"]
    assert outcome.counts == {"requirements": 2, "test_items": 1, "verdicts": 2}
    assert [s["step"] for s in store.finished[1]] == ["extract", "match", "judge", "explain"]
    assert store.finished[1][0]["count"] == {"requirements": 2, "test_items": 1}


def test_without_a_succeeded_run_it_asks_for_the_first_analysis():
    store = ReStore(live=None)
    with pytest.raises(NoAnalysisYet):
        reanalyze_and_save("case-1", "token-a", deps(store))
    assert "start_run" not in store.calls


def test_running_analysis_is_refused():
    store = ReStore(existing="running")
    with pytest.raises(AnalysisExists):
        reanalyze_and_save("case-1", "token-a", deps(store))


def test_failure_discards_only_this_run_and_keeps_requirements():
    class Broken(FakeMatcher):
        def match(self, requirements, test_items):
            raise AiCallFailed("match", "연결 끊김")

    store = ReStore()
    with pytest.raises(AnalysisFailed):
        reanalyze_and_save("case-1", "token-a", deps(store, matcher=Broken()))
    assert "discard_run:run-1" in store.calls and "discard" not in store.calls
    assert store.finished[0] == "failed" and store.finished[1][-1]["step"] == "match"


def test_someone_elses_case_is_not_found():
    store = ReStore()
    with pytest.raises(CaseNotFound):
        reanalyze_and_save("case-2", "token-a", deps(store))
    assert store.calls == []


def test_first_analysis_is_refused_when_a_succeeded_run_exists():
    """0009부터 DB는 진행 중 실행만 막으므로, 첫 분석(문서 읽기부터)은 성공 실행이 있으면 코드가 거절한다."""
    store = ReStore()
    store.succeeded = True
    with pytest.raises(AnalysisExists) as raised:
        analyze_and_save("case-1", "token-a", deps(store))
    assert raised.value.status == "succeeded" and "start_run" not in store.calls


class ManualExtractor:
    """연구원이 넣은 요구 문장(조각 하나 = 요구 하나)에서 조건을 뽑는 가짜. 받은 조각을 기록한다."""

    def __init__(self, fail=False):
        self.fail, self.chunks = fail, []

    def extract_requirements(self, chunks):
        from engine.usecases.ports import AiCallFailed, ExtractedRequirement
        self.chunks = list(chunks)
        if self.fail:
            raise AiCallFailed("읽기 응답이 형식에 맞지 않음")
        return [ExtractedRequirement(c.location, c.text, (Condition("duration", min=96, unit="h"),), "durability_env", "ko") for c in chunks]

    def extract_test_items(self, chunks):
        return []


class SeeingMatcher(FakeMatcher):
    def match(self, requirements, test_items):
        self.seen = list(requirements)
        return super().match(requirements, test_items)


def deps_with(extractor, matcher):
    from dataclasses import replace
    base = deps(ReStore(), matcher=matcher)
    return replace(base, engine=replace(base.engine, extractor=extractor))


def test_manual_requirement_without_conditions_gets_them_from_its_text():
    extractor, matcher = ManualExtractor(), SeeingMatcher()
    reanalyze_and_save("case-1", "token-a", deps_with(extractor, matcher))
    assert [c.text for c in extractor.chunks] == ["연구원이 추가한 요구"]  # AI 요구(R-001)는 다시 읽지 않는다
    manual = next(r for r in matcher.seen if r.requirement_id == "R-017")
    assert manual.conditions == (Condition("duration", min=96, unit="h"),)
    assert next(r for r in matcher.seen if r.requirement_id == "R-001").conditions == TEMP


def test_failed_condition_reading_keeps_going_with_no_conditions():
    extractor, matcher = ManualExtractor(fail=True), SeeingMatcher()
    outcome = reanalyze_and_save("case-1", "token-a", deps_with(extractor, matcher))
    assert outcome.counts["verdicts"] == 2
    assert next(r for r in matcher.seen if r.requirement_id == "R-017").conditions == ()
