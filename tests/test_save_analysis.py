"""분석 결과 저장의 업무 순서(Spec-save-results FR-201~210·213, SC-201~204). DB·네트워크·AI는 가짜."""

import pytest

from engine.usecases.analyze import AnalysisFailed
from engine.usecases.case_ports import (
    AnalysisExists,
    AuthRequired,
    CaseDocument,
    CaseNotFound,
    CaseToAnalyze,
    DocumentsInvalid,
    RunInfo,
    SavedRows,
)
from engine.usecases.ports import AiCallFailed, EnginePorts
from engine.usecases.save_analysis import SaveDeps, analyze_and_save
from tests.test_analyze_usecase import FakeExplainer, FakeExtractor, FakeMatcher, FakeReader

REQ_DOC = CaseDocument("row-req", "requirement", "customer.docx", "user-a/case-1/customer.docx", "D-REQ-A", None)
TEST_DOC = CaseDocument("row-test", "test", "dvpr.xlsx", "user-a/case-1/dvpr.xlsx", "D-DVPR-A", None)
CASE = CaseToAnalyze("case-1", "same_project", (REQ_DOC, TEST_DOC))
INFO = RunInfo("rule-1", "0.5.0", "claude:fake@low")


class FakeAccess:
    def __init__(self, case: CaseToAnalyze = CASE) -> None:
        self.case, self.parsed = case, []

    def user_of(self, token):
        if token != "token-a":
            raise AuthRequired("토큰 없음")
        return "user-a"

    def case_for(self, case_id, user_id):
        if case_id != self.case.case_id or user_id != "user-a":
            raise CaseNotFound(case_id)
        return self.case

    def download(self, document):
        return document.file_name.encode()

    def mark_parsed(self, document, parsed):
        self.parsed.append((document.row_id, parsed))


class FakeStore:
    def __init__(self, existing: str | None = None) -> None:
        self.calls: list[str] = []
        self.existing = existing
        self.finished: tuple | None = None
        self.step_logs: list[list[dict]] = []
        self.succeeded = False

    def has_succeeded_run(self, case_id):
        return self.succeeded

    def start_run(self, case_id, info):
        if self.existing:
            raise AnalysisExists(self.existing)
        self.calls.append("start_run")
        return "run-1"

    def log_steps(self, run_id, steps):
        self.step_logs.append([dict(s) for s in steps])

    def save_extraction(self, case, requirements, test_items):
        self.calls.append(f"save_extraction:{len(requirements)}:{len(test_items)}")
        return SavedRows({r.requirement.requirement_id: f"row-{r.requirement.requirement_id}" for r in requirements},
                         {t.test_item.test_item_id: f"row-{t.test_item.test_item_id}" for t in test_items})

    def save_judgement(self, run_id, verdicts, matches, rows):
        self.calls.append(f"save_judgement:{len(verdicts)}")
        return {v.verdict.requirement_id: f"verdict-{v.verdict.requirement_id}" for v in verdicts}

    def save_explanations(self, verdicts, verdict_rows):
        self.calls.append("save_explanations")

    def finish_run(self, run_id, status, steps, ai):
        self.calls.append(f"finish_run:{status}")
        self.finished = (status, [dict(s) for s in steps], dict(ai))

    def discard_case_results(self, case_id):
        self.calls.append("discard")


def deps(store=None, access=None, matcher=None, explainer=None) -> SaveDeps:
    engine = EnginePorts(FakeReader(), FakeExtractor(), matcher or FakeMatcher(), explainer or FakeExplainer())
    ticks = iter(range(100))
    return SaveDeps(engine, access or FakeAccess(), store or FakeStore(), lambda: INFO,
                    lambda: {"providers_used": ["claude:fake@low"], "switch_reason": None}, lambda: float(next(ticks)))


def test_saves_in_order_and_logs_every_step():
    store = FakeStore()
    outcome = analyze_and_save("case-1", "token-a", deps(store))
    assert store.calls == ["start_run", "save_extraction:2:1", "save_judgement:2", "save_explanations", "finish_run:succeeded"]
    status, steps, ai = store.finished
    assert [s["step"] for s in steps] == ["extract", "match", "judge", "explain"]
    assert all(s["status"] == "done" for s in steps)
    assert ai["providers_used"] == ["claude:fake@low"]
    assert outcome.run_id == "run-1" and outcome.counts == {"requirements": 2, "test_items": 1, "verdicts": 2}


def test_progress_is_logged_before_the_run_finishes():
    store = FakeStore()
    analyze_and_save("case-1", "token-a", deps(store))
    first_logged = store.step_logs[0]
    assert [s["step"] for s in first_logged] == ["extract"] and first_logged[0]["count"] == {"requirements": 2, "test_items": 1}


def test_documents_are_marked_parsed():
    access = FakeAccess()
    analyze_and_save("case-1", "token-a", deps(access=access))
    assert sorted(access.parsed) == [("row-req", True), ("row-test", True)]


def test_failure_in_matching_discards_results_and_records_the_stage():
    store = FakeStore()
    with pytest.raises(AnalysisFailed):
        analyze_and_save("case-1", "token-a", deps(store, matcher=FakeMatcher(fail=True)))
    assert store.calls == ["start_run", "save_extraction:2:1", "discard", "finish_run:failed"]
    status, steps, _ = store.finished
    assert steps[-1]["step"] == "match" and steps[-1]["status"] == "failed" and steps[-1]["error"]


def test_explanation_failure_keeps_the_run_successful():
    class BrokenExplainer:
        def explain(self, requirement, verdict, used_tests):
            raise AiCallFailed("설명 시간 초과")

    store = FakeStore()
    analyze_and_save("case-1", "token-a", deps(store, explainer=BrokenExplainer()))
    assert store.calls[-1] == "finish_run:succeeded"


@pytest.mark.parametrize("token", [None, "", "token-b", "expired"])
def test_without_valid_login_nothing_is_saved(token):
    store = FakeStore()
    with pytest.raises(AuthRequired):
        analyze_and_save("case-1", token, deps(store))
    assert store.calls == []


def test_someone_elses_case_is_not_found_and_nothing_is_saved():
    store = FakeStore()
    with pytest.raises(CaseNotFound):
        analyze_and_save("case-2", "token-a", deps(store))
    assert store.calls == []


@pytest.mark.parametrize("status", ["running", "succeeded"])
def test_existing_run_is_refused(status):
    store = FakeStore(existing=status)
    with pytest.raises(AnalysisExists) as raised:
        analyze_and_save("case-1", "token-a", deps(store))
    assert raised.value.status == status and store.calls == []


@pytest.mark.parametrize("documents", [(TEST_DOC,), (REQ_DOC, REQ_DOC, TEST_DOC)])
def test_requirement_document_must_be_exactly_one(documents):
    store = FakeStore()
    access = FakeAccess(CaseToAnalyze("case-1", "same_project", documents))
    with pytest.raises(DocumentsInvalid):
        analyze_and_save("case-1", "token-a", deps(store, access=access))
    assert store.calls == []


def test_document_without_storage_path_is_invalid_before_running():
    store = FakeStore()
    missing = CaseDocument("row-req", "requirement", "customer.docx", None, "D-REQ-A", None)
    access = FakeAccess(CaseToAnalyze("case-1", "same_project", (missing, TEST_DOC)))
    with pytest.raises(DocumentsInvalid):
        analyze_and_save("case-1", "token-a", deps(store, access=access))
    assert store.calls == []
