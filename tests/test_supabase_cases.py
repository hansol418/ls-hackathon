"""검토 건·문서·주인 확인 어댑터(Spec-save-results FR-207·210·212). 가짜 HTTP."""

import pytest

from engine.adapters.supabase_cases import SupabaseCaseAccess
from engine.adapters.supabase_rest import SupabaseRest
from engine.usecases.case_ports import AuthRequired, CaseDocument, CaseNotFound, DocumentsInvalid, StoreFailed
from tests.supabase_fakes import SECRET, URL, Routes, body_of, headers_of, query_of

CASE_ID = "11111111-1111-1111-1111-111111111111"
USER = "22222222-2222-2222-2222-222222222222"
CASE_ROW = {
    "id": CASE_ID, "kind": "carry_over", "owner_id": USER,
    "documents": [
        {"id": "d-req", "side": "requirement", "file_name": "HVR-C-2026 Rev.A.docx", "storage_path": f"{USER}/{CASE_ID}/req.docx", "version_label": None},
        {"id": "d-test", "side": "test", "file_name": "DVPR-B-2025-기반제품.xlsx", "storage_path": f"{USER}/{CASE_ID}/dvpr.xlsx", "version_label": "v3"},
    ],
}


def access(routes: Routes) -> SupabaseCaseAccess:
    return SupabaseCaseAccess(SupabaseRest(URL, SECRET, routes))


@pytest.mark.parametrize("token", [None, "", "   "])
def test_missing_token_is_auth_required_without_calling(token):
    routes = Routes([])
    with pytest.raises(AuthRequired):
        access(routes).user_of(token)
    assert routes.requests == []


def test_token_is_checked_with_auth_and_secret_only_in_apikey():
    routes = Routes([("GET", "/auth/v1/user", {"id": USER})])
    assert access(routes).user_of("user-token") == USER
    headers = headers_of(routes.requests[0])
    assert headers["authorization"] == "Bearer user-token" and headers["apikey"] == SECRET


@pytest.mark.parametrize("status", [401, 403])
def test_rejected_token_is_auth_required_and_not_echoed(status):
    routes = Routes([("GET", "/auth/v1/user", status)])
    with pytest.raises(AuthRequired) as raised:
        access(routes).user_of("user-token")
    assert "user-token" not in str(raised.value)


def test_case_is_loaded_with_documents_numbers_and_versions():
    routes = Routes([("GET", "/rest/v1/review_cases", [CASE_ROW])])
    case = access(routes).case_for(CASE_ID, USER)
    assert case.kind == "carry_over"
    req, test = case.documents
    assert (req.document_number, req.version, req.side) == ("HVR-C-2026", "Rev.A", "requirement")
    assert (test.document_number, test.version) == ("DVPR-B-2025-기반제품", "v3")
    assert query_of(routes.requests[0])["id"] == [f"eq.{CASE_ID}"]
    assert "authorization" not in headers_of(routes.requests[0])


def test_case_of_someone_else_is_not_found():
    routes = Routes([("GET", "/rest/v1/review_cases", [CASE_ROW | {"owner_id": "someone-else"}])])
    with pytest.raises(CaseNotFound):
        access(routes).case_for(CASE_ID, USER)


def test_missing_case_is_not_found():
    with pytest.raises(CaseNotFound):
        access(Routes([("GET", "/rest/v1/review_cases", [])])).case_for(CASE_ID, USER)


def test_case_id_that_is_not_a_uuid_is_not_found_without_calling():
    routes = Routes([])
    with pytest.raises(CaseNotFound):
        access(routes).case_for("1; drop table", USER)
    assert routes.requests == []


def test_download_reads_the_private_bucket_path():
    routes = Routes([("GET", "/storage/v1/object/documents/", b"file-bytes")])
    document = CaseDocument("d-req", "requirement", "요구.docx", f"{USER}/{CASE_ID}/요구 문서.docx", "요구", None)
    assert access(routes).download(document) == b"file-bytes"
    assert "%EC%9A%94%EA%B5%AC%20" in routes.requests[0].full_url


@pytest.mark.parametrize("status", [400, 404])
def test_missing_file_is_documents_invalid(status):
    document = CaseDocument("d-req", "requirement", "req.docx", "x/y/req.docx", "req", None)
    with pytest.raises(DocumentsInvalid):
        access(Routes([("GET", "/storage/v1/object/", status)])).download(document)


def test_parse_status_is_updated():
    routes = Routes([("PATCH", "/rest/v1/documents", None)])
    document = CaseDocument("d-req", "requirement", "req.docx", "x", "req", None)
    access(routes).mark_parsed(document, False)
    assert body_of(routes.requests[0]) == {"parse_status": "failed"}
    assert query_of(routes.requests[0])["id"] == ["eq.d-req"]


def test_server_error_is_store_failed_with_where():
    with pytest.raises(StoreFailed) as raised:
        access(Routes([("GET", "/rest/v1/review_cases", 500)])).case_for(CASE_ID, USER)
    assert raised.value.where and SECRET not in str(raised.value)
