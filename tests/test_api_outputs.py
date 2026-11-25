"""결과물 API(Spec-outputs FR-306~309, SC-305). 저장소는 가짜."""

import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from api.index import app, output_deps
from engine.usecases.case_outputs import NoAnalysisYet, OutputDeps
from tests.test_outputs import requirement, snapshot, verdict
from tests.test_save_analysis import FakeAccess

client = TestClient(app)
AUTH = {"Authorization": "Bearer token-a"}


class FakeSource:
    def __init__(self, ready=True):
        self.ready = ready

    def snapshot(self, case_id):
        if not self.ready:
            raise NoAnalysisYet(case_id)
        return snapshot([requirement("R-001"), requirement("R-002")],
                        [verdict("R-001", "satisfied"), verdict("R-002", "missing")])


@pytest.fixture(autouse=True)
def reset_overrides():
    yield
    app.dependency_overrides.clear()


def use(source=None):
    app.dependency_overrides[output_deps] = lambda: OutputDeps(FakeAccess(), source or FakeSource())


def test_json_outputs():
    use()
    body = client.get("/api/py/cases/case-1/outputs", headers=AUTH).json()
    assert [row["code"] for row in body["matrix"]] == ["R-001", "R-002"]
    assert [row["code"] for row in body["dr_items"]] == ["R-002"]
    assert body["counts"]["missing"] == 1 and body["plan"][0]["draft_id"] == "ST-001"
    assert body["unrecorded_reuse"] == 2


def test_xlsx_download():
    use()
    response = client.get("/api/py/cases/case-1/outputs.xlsx", headers=AUTH)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert "attachment" in response.headers["content-disposition"]
    assert load_workbook(io.BytesIO(response.content)).sheetnames == ["Compliance Matrix", "DR 요약", "보완 시험 계획 초안"]


def test_without_login_is_401():
    use()
    assert client.get("/api/py/cases/case-1/outputs").status_code == 401


def test_someone_elses_case_is_404():
    use()
    assert client.get("/api/py/cases/case-2/outputs.xlsx", headers=AUTH).status_code == 404


def test_no_successful_analysis_is_409():
    use(FakeSource(ready=False))
    response = client.get("/api/py/cases/case-1/outputs", headers=AUTH)
    assert response.status_code == 409 and response.json()["error"]["code"] == "NO_ANALYSIS"
