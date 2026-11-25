"""읽기 → 뽑기 → 짝짓기 → 판정 → 설명 조립(Spec FR-001·005·007·010·042·043·050~052, EC-1~3·8).

AI와 파일은 가짜 구현으로 대신한다. 실제 Claude·파일 읽기는 단계 D·E 어댑터에서 따로 시험한다.
"""

from dataclasses import asdict

import pytest

from engine.domain.explanation_guard import Explanation
from engine.domain.models import Condition, Match
from engine.usecases.analyze import AnalysisFailed, AnalysisRequest, analyze
from engine.usecases.ports import (
    AiCallFailed,
    DocumentInput,
    EnginePorts,
    ExtractedRequirement,
    ExtractedTestItem,
    MatchResult,
    ReadResult,
    SourceLocation,
    TextChunk,
)

REQ_DOC = DocumentInput("D-REQ-A", "customer.docx", b"req")
TEST_DOC = DocumentInput("D-DVPR-A", "dvpr.xlsx", b"test")


def cycles(n):
    return Condition(key="cycles", min=n)


class FakeReader:
    def __init__(self, broken=()):
        self.broken = set(broken)

    def read(self, document):
        if document.document_id in self.broken:
            return ReadResult(chunks=(), error_code="READ_UNREADABLE", cause="글자를 뽑을 수 없는 PDF", hint="텍스트 PDF나 Word로 다시 올려 주세요")
        location = SourceLocation(document_id=document.document_id, section="1")
        return ReadResult(chunks=(TextChunk(location, document.document_id),))


class FakeExtractor:
    def extract_requirements(self, chunks):
        return [
            ExtractedRequirement(SourceLocation("D-REQ-A", section="4.1"), "30 cycles shall pass.", (cycles(30),), "durability_env", "en"),
            ExtractedRequirement(SourceLocation("D-REQ-A", section="4.2"), "60 cycles shall pass.", (cycles(60),), "durability_env", "en"),
        ]

    def extract_test_items(self, chunks):
        return [ExtractedTestItem(SourceLocation("D-DVPR-A", sheet="DVP&R", row=7), "온도사이클 30사이클 합", (cycles(30),), "pass")]


class FakeMatcher:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0

    def match(self, requirements, test_items):
        self.calls += 1
        if self.fail:
            raise AiCallFailed("짝짓기 응답이 형식에 맞지 않음")
        only_test = test_items[0].test_item_id
        return {r.requirement_id: MatchResult((Match(only_test, 0.9),), (Match(only_test, 0.9),)) for r in requirements}


class FakeExplainer:
    def __init__(self, text="60회 요구 중 30회만 시험했습니다.", fail=False):
        self.text = text
        self.fail = fail

    def explain(self, requirement, verdict, used_tests):
        if self.fail:
            raise AiCallFailed("시간 초과")
        return Explanation(text=self.text, risk="", supplementary_test=())


def run(reader=None, matcher=None, explainer=None, case_kind="same_project", tests=(TEST_DOC,)):
    request = AnalysisRequest(case_kind=case_kind, requirement_document=REQ_DOC, test_documents=tuple(tests))
    ports = EnginePorts(reader or FakeReader(), FakeExtractor(), matcher or FakeMatcher(), explainer or FakeExplainer())
    return analyze(request, ports)


def test_full_flow_assigns_ids_in_document_order_and_judges():
    result = run()
    assert [r.requirement.requirement_id for r in result.requirements] == ["R-001", "R-002"]
    assert [t.test_item.test_item_id for t in result.test_items] == ["T-001"]
    assert [v.verdict.verdict for v in result.verdicts] == ["satisfied", "partial"]


def test_bulk_reasons_and_candidates_are_carried():
    first = run().verdicts[0]
    assert first.bulk_exclude_reasons == ()
    assert first.candidates == (Match("T-001", 0.9),)


def test_explanation_only_for_non_satisfied_and_guarded():
    satisfied, partial = run().verdicts
    assert satisfied.explanation is None
    assert partial.explanation.text == "60회 요구 중 30회만 시험했습니다."


def test_invented_number_in_explanation_becomes_no_explanation():
    _, partial = run(explainer=FakeExplainer(text="90회 시험이 필요합니다.")).verdicts
    assert partial.verdict.verdict == "partial"
    assert partial.explanation is None
    assert "90" in partial.explanation_note


def test_explainer_failure_keeps_verdict():
    _, partial = run(explainer=FakeExplainer(fail=True)).verdicts
    assert partial.verdict.verdict == "partial"
    assert partial.explanation is None
    assert "시간 초과" in partial.explanation_note


def test_matcher_failure_reports_stage_cause_and_hint():
    with pytest.raises(AnalysisFailed) as error:
        run(matcher=FakeMatcher(fail=True))
    assert error.value.stage == "match"
    assert "형식" in error.value.cause
    assert error.value.hint


def test_unreadable_test_document_is_reported_and_others_continue():
    result = run(reader=FakeReader(broken={"D-DVPR-A"}))
    assert [e.document_id for e in result.document_errors] == ["D-DVPR-A"]
    assert result.document_errors[0].error_code == "READ_UNREADABLE"
    assert [v.verdict.verdict for v in result.verdicts] == ["missing", "missing"]


def test_no_test_documents_means_all_missing_without_calling_matcher():
    matcher = FakeMatcher()
    result = run(matcher=matcher, tests=())
    assert {v.verdict.verdict for v in result.verdicts} == {"missing"}
    assert matcher.calls == 0


def test_unreadable_requirement_document_gives_zero_requirements():
    result = run(reader=FakeReader(broken={"D-REQ-A"}))
    assert result.requirements == ()
    assert result.verdicts == ()
    assert result.document_errors[0].document_id == "D-REQ-A"


def test_carry_over_uses_same_rules():
    same = [v.verdict for v in run().verdicts]
    carry = [v.verdict for v in run(case_kind="carry_over").verdicts]
    assert same == carry


def test_unknown_case_kind_is_rejected():
    with pytest.raises(ValueError):
        run(case_kind="whatever")


def test_same_input_same_result():
    assert asdict(run()) == asdict(run())


# ---- 시험 항목 번호: 문서의 시험 번호(DV-01 등)를 그대로 쓴다(정현 정답과 화면이 같은 번호를 보게, 2026-11-25) ----
from engine.usecases.analyze import assign_test_item_ids  # noqa: E402


def labelled(label):
    return ExtractedTestItem(SourceLocation("D-T", sheet="DVP&R", row=7), "x", (cycles(30),), "pass", label)


def test_document_test_numbers_become_ids():
    assert assign_test_item_ids([labelled("DV-01"), labelled("DV-02")]) == ["DV-01", "DV-02"]


def test_missing_or_duplicate_numbers_fall_back_to_engine_numbers():
    assert assign_test_item_ids([labelled("DV-01"), labelled(""), labelled("DV-01"), labelled(" T-03 ")]) == [
        "DV-01", "T-002", "T-003", "T-03",
    ]


def test_engine_number_never_collides_with_a_document_number():
    assert assign_test_item_ids([labelled(""), labelled("T-001")]) == ["T-001#2", "T-001"]


# ---- 속도(2026-11-25 한솔 결정 ①~③): 성적서는 한 번 읽어 저장, 요구서·성적서는 동시에, 판정 먼저·설명은 나중 ----
import threading  # noqa: E402

from engine.usecases.analyze import explain_verdicts  # noqa: E402


class MemoryCache:
    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def put(self, key, items):
        self.store[key] = list(items)


class CountingExtractor(FakeExtractor):
    def __init__(self, barrier=None):
        self.test_calls = 0
        self.barrier = barrier

    def extract_requirements(self, chunks):
        if self.barrier:
            self.barrier.wait(timeout=2)
        return super().extract_requirements(chunks)

    def extract_test_items(self, chunks):
        if self.barrier:
            self.barrier.wait(timeout=2)
        self.test_calls += 1
        return super().extract_test_items(chunks)


def run_with(extractor, cache=None, tag="claude:x|0.4.0", tests=(TEST_DOC,), explain=True):
    request = AnalysisRequest(case_kind="same_project", requirement_document=REQ_DOC, test_documents=tuple(tests))
    ports = EnginePorts(FakeReader(), extractor, FakeMatcher(), FakeExplainer(), test_cache=cache, cache_tag=tag)
    return analyze(request, ports, explain=explain)


def test_same_test_document_is_read_by_ai_only_once():
    cache, extractor = MemoryCache(), CountingExtractor()
    first = run_with(extractor, cache)
    second = run_with(extractor, cache)
    assert extractor.test_calls == 1
    assert asdict(first) == asdict(second)


def test_cache_is_not_reused_when_model_or_prompt_changes():
    cache, extractor = MemoryCache(), CountingExtractor()
    run_with(extractor, cache, tag="claude:x|0.4.0")
    run_with(extractor, cache, tag="claude:y|0.4.0")
    assert extractor.test_calls == 2


def test_cached_items_take_the_new_document_id():
    cache, extractor = MemoryCache(), CountingExtractor()
    run_with(extractor, cache)
    renamed = DocumentInput("D-DVPR-B", "dvpr.xlsx", b"test", "v3")
    result = run_with(extractor, cache, tests=(renamed,))
    assert {(t.source.document_id, t.source.version) for t in result.test_items} == {("D-DVPR-B", "v3")}


def test_each_test_document_is_extracted_separately():
    extractor = CountingExtractor()
    run_with(extractor, tests=(TEST_DOC, DocumentInput("D-DVPR-2", "b.xlsx", b"t2")))
    assert extractor.test_calls == 2


def test_requirement_and_test_documents_are_read_at_the_same_time():
    # 차례로 부르면 장벽(barrier)이 2초 뒤 깨져 실패한다.
    run_with(CountingExtractor(barrier=threading.Barrier(2)))


def test_verdicts_come_first_and_explanations_can_be_added_later():
    without = run_with(CountingExtractor(), explain=False)
    assert all(v.explanation is None and v.explanation_note is None for v in without.verdicts)
    ports = EnginePorts(FakeReader(), CountingExtractor(), FakeMatcher(), FakeExplainer())
    explained = explain_verdicts(without, ports)
    assert [v.verdict for v in explained.verdicts] == [v.verdict for v in without.verdicts]
    assert explained.verdicts[1].explanation.text == "60회 요구 중 30회만 시험했습니다."
    assert explained == run_with(CountingExtractor())
