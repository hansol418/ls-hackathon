"""성적서 시험 항목 저장소의 Supabase 구현(배포용). 표준 라이브러리 HTTP로 PostgREST를 부른다(새 라이브러리 없음, 2026-11-25 결정).

Vercel 함수는 파일이 요청 사이에 남지 않아 DB(test_item_extractions, 마이그레이션 0004)에 둔다.
저장소는 속도를 위한 것이라, 연결이 안 되면 경고를 남기고 AI로 새로 읽는다(분석은 멈추지 않는다).
비밀 키는 apikey 머리글에만 넣는다(새 sb_secret_ 키는 Authorization에 넣으면 거절된다).
"""

import logging
from collections.abc import Sequence

from engine.adapters.supabase_rest import RestError, Send, SupabaseRest, _send
from engine.adapters.test_item_cache import item_from_json, item_to_json
from engine.usecases.ports import ExtractedTestItem

TABLE = "test_item_extractions"
_HINT = "SUPABASE_URL·SUPABASE_SECRET_KEY와 마이그레이션 0004 적용 여부를 확인하세요. 이번 분석은 AI로 새로 읽습니다."
log = logging.getLogger(__name__)


class SupabaseTestItemCache:
    def __init__(self, base_url: str, secret_key: str, send: Send = _send) -> None:
        self.rest = SupabaseRest(base_url, secret_key, send)
        self.endpoint = f"{self.rest.base_url}/rest/v1/{TABLE}"

    def get(self, key: str) -> list[ExtractedTestItem] | None:
        rows = self._call("읽기", "GET", query={"cache_key": f"eq.{key}", "select": "items"})
        if not rows:
            return None
        try:
            return [item_from_json(row) for row in rows[0]["items"]]
        except (KeyError, TypeError, ValueError):
            log.warning("%s 읽기: 저장된 행 모양이 맞지 않아 없던 것으로 봄. %s", TABLE, _HINT)
            return None

    def put(self, key: str, items: Sequence[ExtractedTestItem]) -> None:
        body = {"cache_key": key, "items": [item_to_json(i) for i in items]}
        self._call("저장", "POST", body=body, headers={"Prefer": "resolution=merge-duplicates,return=minimal"})

    def _call(self, action: str, method: str, **kwargs) -> list | None:
        try:
            return self.rest.call(method, f"/rest/v1/{TABLE}", **kwargs)
        except RestError as error:
            log.warning("%s %s 실패: %s. %s", TABLE, action, error, _HINT)
        except ValueError as error:
            log.warning("%s %s 실패: %s. %s", TABLE, action, type(error).__name__, _HINT)
        return None
