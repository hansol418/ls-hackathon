"""요구 문서만·시험 문서만 따로 읽기(엔진 속도 2차 Spec FR-110~112, SC-107).

화면은 두 요청을 동시에 보내 요구사항 목록을 먼저 띄운다. 따로 받은 결과를 합치면 한 번에 읽기와 같아야 한다.
"""

from tests.test_api_analyze import client, extract_body, reset_overrides, use_ports  # noqa: F401  (자동 픽스처)


def requirements_body():
    body = extract_body()
    return {"case_kind": body["case_kind"], "requirement_document": body["requirement_document"]}


def split_tests_body():
    body = extract_body()
    return {"case_kind": body["case_kind"], "test_documents": body["test_documents"]}


def test_requirements_only_returns_requirements_without_test_items():
    use_ports()
    body = client.post("/api/py/analyze/extract/requirements", json=requirements_body()).json()
    assert [r["requirement_id"] for r in body["requirements"]] == ["R-001", "R-002"]
    assert "test_items" not in body
    assert body["document_errors"] == [] and body["ai"]["prompt_version"]


def test_tests_only_returns_test_items_without_requirements():
    use_ports()
    body = client.post("/api/py/analyze/extract/tests", json=split_tests_body()).json()
    assert [t["test_item_id"] for t in body["test_items"]] == ["T-001"]
    assert "requirements" not in body
    assert body["document_errors"] == []


def test_split_results_equal_the_combined_request():
    use_ports()
    combined = client.post("/api/py/analyze/extract", json=extract_body()).json()
    requirements = client.post("/api/py/analyze/extract/requirements", json=requirements_body()).json()
    tests = client.post("/api/py/analyze/extract/tests", json=split_tests_body()).json()
    assert requirements["requirements"] == combined["requirements"]
    assert tests["test_items"] == combined["test_items"]


def test_tests_only_without_documents_is_400():
    use_ports()
    response = client.post("/api/py/analyze/extract/tests", json={"case_kind": "same_project", "test_documents": []})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INPUT_INVALID"


def test_unreadable_test_document_is_reported_not_failed():
    use_ports()
    body = split_tests_body()
    body["test_documents"][0] = {"document_id": "D-X", "filename": "x.hwp", "content_base64": "aHdw"}
    result = client.post("/api/py/analyze/extract/tests", json=body).json()
    assert result["document_errors"][0]["error_code"] == "READ_UNSUPPORTED"
    assert result["test_items"] == []
