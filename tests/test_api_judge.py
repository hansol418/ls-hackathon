"""POST /api/py/judge: 조건이 뽑힌 요구·시험 항목과 짝을 받아 규칙 판정을 돌려준다(Spec FR-037·040·050, Plan 2장 계약).

AI를 부르지 않으므로 같은 입력이면 같은 결과다. 화면(원준)이 파일 분석 전에 먼저 붙일 수 있는 주소다.
"""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from api.index import app

client = TestClient(app)
EV_DIR = Path(__file__).parent / "fixtures" / "dev" / "ev-relay"


def _read(name):
    return json.loads((EV_DIR / name).read_text(encoding="utf-8"))


def ev_body():
    labels = _read("gold.json")["labels"]
    return {
        "case_kind": "same_project",
        "requirements": _read("requirements.json"),
        "test_items": _read("test_items.json"),
        "matches": [
            {"requirement_id": label["requirement_id"], "matches": [{"test_item_id": t, "confidence": 0.9} for t in label["match"]["test_item_ids"]]}
            for label in labels
        ],
    }


def test_ev_relay_verdicts_match_answers():
    response = client.post("/api/py/judge", json=ev_body())
    assert response.status_code == 200
    gold = {label["requirement_id"]: label for label in _read("gold.json")["labels"]}
    for row in response.json()["verdicts"]:
        expected = gold[row["requirement_id"]]
        assert (row["verdict"], row["reasons"]) == (expected["verdict"], expected["reasons"]), row["requirement_id"]


def test_response_carries_rule_version_and_contract_fields():
    body = client.post("/api/py/judge", json=ev_body()).json()
    assert body["rule_version"]
    first = body["verdicts"][0]
    assert set(first) >= {"requirement_id", "verdict", "reasons", "missing_conditions", "bulk_exclude_reasons", "candidates", "rule_version"}


def test_missing_items_and_flat_range_notation():
    verdicts = {v["requirement_id"]: v for v in client.post("/api/py/judge", json=ev_body()).json()["verdicts"]}
    assert verdicts["REQ_A_MECH_010"]["missing_conditions"] == [{"key": "axes", "missing_items": ["X", "Y"]}]
    cycles = verdicts["REQ_A_ENV_020"]["missing_conditions"][0]
    assert (cycles["min"], cycles["min_inclusive"], cycles["max"], cycles["max_inclusive"]) == (15, False, 30, True)


def test_same_input_same_output():
    first = client.post("/api/py/judge", json=ev_body()).json()
    second = client.post("/api/py/judge", json=ev_body()).json()
    assert first == second


def test_requirement_without_match_entry_is_missing():
    body = ev_body()
    body["matches"] = []
    verdicts = client.post("/api/py/judge", json=body).json()["verdicts"]
    assert {v["verdict"] for v in verdicts} == {"missing"}


def test_bulk_exclusion_shows_for_low_confidence_satisfied():
    body = ev_body()
    for entry in body["matches"]:
        if entry["requirement_id"] == "REQ_A_ENV_010":
            entry["matches"][0]["confidence"] = 0.7
    verdicts = {v["requirement_id"]: v for v in client.post("/api/py/judge", json=body).json()["verdicts"]}
    assert verdicts["REQ_A_ENV_010"]["bulk_exclude_reasons"] == ["confidence_below_threshold"]


def _error(response):
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["where"] and error["cause"] and error["hint"]
    return error


def test_missing_field_is_400_with_location_cause_hint():
    body = ev_body()
    del body["requirements"][0]["requirement_id"]
    assert _error(client.post("/api/py/judge", json=body))["code"] == "INPUT_INVALID"


def test_unknown_test_item_in_matches_is_400():
    body = ev_body()
    body["matches"][0]["matches"] = [{"test_item_id": "NOPE", "confidence": 0.9}]
    error = _error(client.post("/api/py/judge", json=body))
    assert "NOPE" in error["cause"]


def test_unknown_case_kind_is_400():
    body = ev_body()
    body["case_kind"] = "whatever"
    assert _error(client.post("/api/py/judge", json=body))["code"] == "INPUT_INVALID"


def test_confidence_out_of_range_is_400():
    body = ev_body()
    body["matches"][0]["matches"][0]["confidence"] = 1.5
    assert _error(client.post("/api/py/judge", json=body))["code"] == "INPUT_INVALID"


def test_health_still_ok():
    assert client.get("/api/py/health").json() == {"status": "ok"}


# 요청의 원문 위치를 응답에 돌려준다(2026-11-25 결정, 정현 제안 가)
def test_source_in_request_is_echoed_in_verdicts():
    body = ev_body()
    verdicts = {v["requirement_id"]: v for v in client.post("/api/py/judge", json=body).json()["verdicts"]}
    expected = {r["requirement_id"]: r["source"] for r in body["requirements"]}
    assert all(verdicts[rid]["source"] == source for rid, source in expected.items())


def test_source_is_null_when_not_given():
    body = ev_body()
    for requirement in body["requirements"]:
        requirement.pop("source", None)
    assert all(v["source"] is None for v in client.post("/api/py/judge", json=body).json()["verdicts"])


def test_standard_object_condition_is_accepted():
    body = ev_body()
    body["requirements"][0]["conditions"].append({"key": "standard", "value": {"id": "ISO 16750-4", "edition": "2023"}})
    body["test_items"][0]["conditions"].append({"key": "standard", "value": {"id": "ISO 16750-4", "edition": "2010"}})
    verdicts = {v["requirement_id"]: v for v in client.post("/api/py/judge", json=body).json()["verdicts"]}
    assert (verdicts["REQ_A_ENV_010"]["verdict"], verdicts["REQ_A_ENV_010"]["reasons"]) == ("needs_review", ["edition_incomparable"])
