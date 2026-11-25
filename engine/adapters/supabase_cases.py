"""검토 건·문서 읽기, 사용자 토큰 확인, 보관함 파일 받기(Spec-save-results FR-207·210·212). CaseAccess 구현.

서버는 secret 키로 읽어 RLS를 거치지 않으므로, 주인 확인(owner_id = 토큰의 사용자)을 여기서 직접 한다.
"""

import re
import urllib.parse

from engine.adapters.document_names import split_document_name
from engine.adapters.supabase_rest import RestError, SupabaseRest
from engine.usecases.case_ports import (
    AuthRequired,
    CaseDocument,
    CaseNotFound,
    CaseToAnalyze,
    DocumentsInvalid,
    StoreFailed,
)

BUCKET = "documents"
_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_CASE_COLUMNS = "id,kind,owner_id,documents(id,side,file_name,storage_path,version_label)"


class SupabaseCaseAccess:
    def __init__(self, rest: SupabaseRest) -> None:
        self.rest = rest

    def user_of(self, token: str | None) -> str:
        if not token or not token.strip():
            raise AuthRequired("로그인이 필요합니다. 화면에서 다시 로그인해 주세요")
        try:
            user = self.rest.call("GET", "/auth/v1/user", headers={"Authorization": f"Bearer {token.strip()}"})
        except RestError as error:
            if error.status in (400, 401, 403):
                raise AuthRequired("로그인 정보가 만료되었거나 올바르지 않습니다. 다시 로그인해 주세요") from None
            raise StoreFailed("로그인 확인(Auth)", error.detail) from None
        return user["id"]

    def case_for(self, case_id: str, user_id: str) -> CaseToAnalyze:
        if not _UUID.match(case_id):
            raise CaseNotFound(case_id)
        rows = self._call("검토 건 읽기(review_cases)", "GET", "/rest/v1/review_cases",
                          query={"id": f"eq.{case_id}", "select": _CASE_COLUMNS})
        if not rows or rows[0]["owner_id"] != user_id:
            raise CaseNotFound(case_id)
        row = rows[0]
        return CaseToAnalyze(row["id"], row["kind"], tuple(_document(d) for d in row.get("documents") or []))

    def download(self, document: CaseDocument) -> bytes:
        path = urllib.parse.quote(document.storage_path or "", safe="/")
        try:
            return self.rest.call("GET", f"/storage/v1/object/{BUCKET}/{path}", raw=True)
        except RestError as error:
            if error.status in (400, 404):
                raise DocumentsInvalid(f"보관함에서 {document.file_name}을(를) 찾을 수 없습니다. 파일을 다시 올려 주세요") from None
            raise StoreFailed(f"보관함 파일 받기({document.file_name})", error.detail) from None

    def mark_parsed(self, document: CaseDocument, parsed: bool) -> None:
        self._call("문서 읽기 상태(documents)", "PATCH", "/rest/v1/documents",
                   query={"id": f"eq.{document.row_id}"}, body={"parse_status": "parsed" if parsed else "failed"})

    def _call(self, where: str, method: str, path: str, **kwargs):
        try:
            return self.rest.call(method, path, **kwargs)
        except RestError as error:
            raise StoreFailed(where, error.detail) from None


def _document(row: dict) -> CaseDocument:
    number, version_in_name = split_document_name(row["file_name"])
    return CaseDocument(row["id"], row["side"], row["file_name"], row.get("storage_path"), number,
                        row.get("version_label") or version_in_name)
