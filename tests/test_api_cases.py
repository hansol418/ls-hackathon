"""검토 건 분석·저장 API(Spec-save-results FR-207·208·213, Plan 계약 표). 저장소·AI는 가짜."""

import pytest
from fastapi.testclient import TestClient

from api.index import app, save_deps
from engine.usecases.case_ports import CaseToAnalyze, StoreFailed
from tests.test_analyze_usecase import FakeMatcher
from tests.test_save_analysis import CASE, FakeAccess, FakeStore, deps

client = TestClient(app)
URL = "/api/py/cases/case-1/analyze"
AUTH = {"Authorization": "Bearer token-a"}


@pytest.fixture(autouse=True)
def reset_overrides():
    yield
    app.dependency_overrides.clear()


def use(save):
    app.dependency_overrides[save_deps] = lambda: save


def error_code(response):
    return response.json()["error"]["code"]


def test_success_returns_run_counts_and_ai():
    use(deps())
    response = client.post(URL, headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert body["run_id"] == "run-1" and body["status"] == "succeeded"
    assert body["counts"] == {"requirements": 2, "test_items": 1, "verdicts": 2}
    assert body["ai"]["providers_used"] == ["claude:fake@low"]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "token-a"}, {"Authorization": "Bearer token-b"}])
def test_without_valid_login_is_401(headers):
    use(deps())
    response = client.post(URL, headers=headers)
    assert response.status_code == 401 and error_code(response) == "AUTH_REQUIRED"


def test_someone_elses_case_is_404():
    use(deps())
    response = client.post("/api/py/cases/case-2/analyze", headers=AUTH)
    assert response.status_code == 404 and error_code(response) == "CASE_NOT_FOUND"


def test_existing_run_is_409_with_status():
    use(deps(FakeStore(existing="succeeded")))
    response = client.post(URL, headers=AUTH)
    assert response.status_code == 409 and error_code(response) == "ANALYSIS_EXISTS"
    assert response.json()["error"]["where"] == "succeeded"


def test_existing_run_message_is_plain_korean():
    """리허설(원준 11/26): 다시 분석을 연달아 누르면 'running', 'POST …/reanalyze'가 화면에 그대로 보였다."""
    for status, cause_word, hint_word in (("running", "분석하고 있습니다", "기다려"), ("succeeded", "분석을 마쳤습니다", "다시 분석")):
        use(deps(FakeStore(existing=status)))
        error = client.post(URL, headers=AUTH).json()["error"]
        shown = error["cause"] + error["hint"]
        assert cause_word in error["cause"] and hint_word in error["hint"]
        assert status not in shown and "POST" not in shown and "/reanalyze" not in shown


def test_missing_requirement_document_is_400():
    access = FakeAccess(CaseToAnalyze("case-1", "same_project", CASE.documents[1:]))
    use(deps(access=access))
    response = client.post(URL, headers=AUTH)
    assert response.status_code == 400 and error_code(response) == "DOCUMENTS_INVALID"


def test_ai_failure_is_502_and_run_is_failed():
    store = FakeStore()
    use(deps(store, matcher=FakeMatcher(fail=True)))
    response = client.post(URL, headers=AUTH)
    assert response.status_code == 502 and error_code(response) == "AI_FAILED"
    assert store.finished[0] == "failed"


def test_store_failure_is_503_with_where():
    class BrokenStore(FakeStore):
        def save_extraction(self, case, requirements, test_items):
            raise StoreFailed("requirements 저장", "connection reset")

    use(deps(BrokenStore()))
    response = client.post(URL, headers=AUTH)
    assert response.status_code == 503 and error_code(response) == "STORE_FAILED"
    assert response.json()["error"]["where"] == "requirements 저장"


def test_reanalyze_route_reruns_and_reports_counts():
    from tests.test_reanalyze import ReStore
    use(deps(ReStore()))
    response = client.post("/api/py/cases/case-1/reanalyze", headers=AUTH)
    assert response.status_code == 200 and response.json()["counts"] == {"requirements": 2, "test_items": 1, "verdicts": 2}


def test_reanalyze_without_first_analysis_is_409_no_analysis():
    from tests.test_reanalyze import ReStore
    use(deps(ReStore(live=None)))
    response = client.post("/api/py/cases/case-1/reanalyze", headers=AUTH)
    assert response.status_code == 409 and error_code(response) == "NO_ANALYSIS"
