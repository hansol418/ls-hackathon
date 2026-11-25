"""단계별 분석 API(Spec FR-050~052, NFR-003): extract → match → judge(이미 있음) → explain.

Vercel 함수 실행 상한(Hobby 300초) 안에서 요청마다 짧게 끝나도록 단계를 나눴다(2026-11-25 실측·결정).
파일은 JSON 안에 base64로 받는다(새 라이브러리 없음). AI는 가짜로 바꿔 끼우고, 문서 읽기는 진짜를 쓴다.
"""

import base64

import pytest
from fastapi.testclient import TestClient

from api.index import app, engine_ports
from engine.adapters.ai_fallback import FallbackAsker
from engine.adapters.env_settings import SettingMissing
from engine.adapters.readers import FileDocumentReader
from engine.usecases.ports import AiCallFailed, EnginePorts
from tests.test_analyze_usecase import FakeExplainer, FakeExtractor, FakeMatcher
from tests.test_readers import docx_bytes, xlsx_bytes

client = TestClient(app)
LABELLED = type("Labelled", (), {"label": "fake:ai", "__call__": lambda self, p, s: {}})()


def use_ports(extractor=None, matcher=None, explainer=None):
    ports = EnginePorts(FileDocumentReader(), extractor or FakeExtractor(), matcher or FakeMatcher(), explainer or FakeExplainer())
    app.dependency_overrides[engine_ports] = lambda: (ports, FallbackAsker(LABELLED, None))


@pytest.fixture(autouse=True)
def reset_overrides():
    yield
    app.dependency_overrides.clear()


def b64(content):
    return base64.b64encode(content).decode("ascii")


def extract_body():
    return {
        "case_kind": "same_project",
        "requirement_document": {"document_id": "D-REQ-A", "filename": "spec.docx", "version": "Rev.A",
                                 "content_base64": b64(docx_bytes(["4.1 30 cycles shall pass.", "4.2 60 cycles shall pass."]))},
        "test_documents": [{"document_id": "D-DVPR-A", "filename": "dvpr.xlsx",
                            "content_base64": b64(xlsx_bytes({"DVP&R": [["DV-01", "온도사이클 30사이클", "합"]]}))}],
    }


# ---- extract ----
def test_extract_returns_requirements_test_items_and_ai():
    use_ports()
    body = client.post("/api/py/analyze/extract", json=extract_body()).json()
    assert [r["requirement_id"] for r in body["requirements"]] == ["R-001", "R-002"]
    assert body["requirements"][0]["source"]["section"] == "4.1"
    assert body["requirements"][0]["conditions"][0]["key"] == "cycles"
    assert [t["test_item_id"] for t in body["test_items"]] == ["T-001"]
    assert body["document_errors"] == []
    assert body["ai"]["providers_used"] == [] and body["ai"]["prompt_version"]


def test_unreadable_document_is_reported_not_failed():
    use_ports()
    request = extract_body()
    request["test_documents"][0] = {"document_id": "D-X", "filename": "x.hwp", "content_base64": b64(b"hwp")}
    body = client.post("/api/py/analyze/extract", json=request).json()
    assert body["document_errors"][0]["error_code"] == "READ_UNSUPPORTED"


def test_bad_base64_is_400():
    use_ports()
    request = extract_body()
    request["requirement_document"]["content_base64"] = "@@@ not base64 @@@"
    response = client.post("/api/py/analyze/extract", json=request)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INPUT_INVALID"


def test_ai_failure_is_502_with_stage():
    class Broken(FakeExtractor):
        def extract_requirements(self, chunks):
            raise AiCallFailed("시간 초과")

    use_ports(extractor=Broken())
    response = client.post("/api/py/analyze/extract", json=extract_body())
    assert response.status_code == 502
    error = response.json()["error"]
    assert (error["code"], error["where"]) == ("AI_FAILED", "extract")
    assert "시간 초과" in error["cause"] and error["hint"]


def test_missing_ai_settings_is_500_with_hint():
    def missing():
        raise SettingMissing("환경변수 CLAUDE_MODEL가 비어 있음 ...")

    app.dependency_overrides[engine_ports] = missing
    response = client.post("/api/py/analyze/extract", json=extract_body())
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AI_SETTINGS_MISSING"


# ---- match → judge → explain 이어 부르기 ----
def test_stages_chain_into_judge_and_explain():
    use_ports()
    extracted = client.post("/api/py/analyze/extract", json=extract_body()).json()
    pair = {"case_kind": "same_project", "requirements": extracted["requirements"], "test_items": extracted["test_items"]}
    matched = client.post("/api/py/analyze/match", json=pair).json()
    assert [m["requirement_id"] for m in matched["matches"]] == ["R-001", "R-002"]
    full = {**pair, "matches": matched["matches"]}
    verdicts = client.post("/api/py/judge", json=full).json()["verdicts"]
    assert [v["verdict"] for v in verdicts] == ["satisfied", "partial"]
    explained = client.post("/api/py/analyze/explain", json=full).json()["explanations"]
    assert [e["requirement_id"] for e in explained] == ["R-001", "R-002"]
    assert explained[0]["explanation"] is None and explained[0]["explanation_note"] is None
    assert explained[1]["explanation"]["text"] == "60회 요구 중 30회만 시험했습니다."


def test_match_with_no_test_items_skips_ai():
    class Exploding(FakeMatcher):
        def match(self, requirements, test_items):
            raise AssertionError("시험 항목이 없으면 짝짓기 AI를 부르지 않는다")

    use_ports(matcher=Exploding())
    body = {"case_kind": "same_project", "requirements": [{"requirement_id": "R-001", "conditions": []}], "test_items": []}
    assert client.post("/api/py/analyze/match", json=body).json()["matches"] == []


def test_explain_failure_keeps_note_not_error():
    use_ports(explainer=FakeExplainer(fail=True))
    extracted = client.post("/api/py/analyze/extract", json=extract_body()).json()
    pair = {"case_kind": "same_project", "requirements": extracted["requirements"], "test_items": extracted["test_items"]}
    full = {**pair, "matches": client.post("/api/py/analyze/match", json=pair).json()["matches"]}
    explained = client.post("/api/py/analyze/explain", json=full).json()["explanations"]
    assert explained[1]["explanation"] is None and "시간 초과" in explained[1]["explanation_note"]
