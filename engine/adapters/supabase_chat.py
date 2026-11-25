"""챗봇 맥락 읽기와 질문 기록(Spec-chatbot FR-403·408·409·411). ChatContextSource·ChatLog 구현.

맥락은 질문한 사람의 이 검토 건(결과물 스냅숏 재사용) + 판정 기준표 + 그 사람의 다른 검토 건 확정 이력뿐이다.
서버(secret 키)로 읽으므로 사용자 범위를 여기서 직접 건다(owner_id = 질문한 사람).
"""

from collections.abc import Callable

from engine.adapters.supabase_rest import RestError, SupabaseRest
from engine.usecases.case_outputs import NoAnalysisYet, OutputSource
from engine.usecases.case_ports import StoreFailed
from engine.usecases.chat import ChatAnswer
from engine.usecases.chat_tools import ChatContext, CriterionRow, HistoryRow
from engine.usecases.outputs import build_outputs

_CRITERIA_COLUMNS = ("part_family,standard,clause,condition_key,min,min_inclusive,max,max_inclusive,value,unit,"
                     "source_url,evidence_level,version_label")
_HISTORY_CASES = 20  # 이력 검색에 쓰는 같은 사용자의 최근 검토 건 수


class SupabaseChatContextSource:
    def __init__(self, rest: SupabaseRest, outputs: OutputSource) -> None:
        self.rest, self.outputs = rest, outputs

    def context_for(self, case_id: str, user_id: str) -> ChatContext:
        try:
            snapshot = self.outputs.snapshot(case_id)
            outputs, tests = build_outputs(snapshot), snapshot.tests
        except NoAnalysisYet:
            outputs, tests = None, ()
        criteria = tuple(CriterionRow(**row) for row in _latest_version(self._get("judgement_criteria", {"select": _CRITERIA_COLUMNS})))
        return ChatContext(outputs, tests, criteria, self._history(case_id, user_id))

    def _history(self, case_id: str, user_id: str) -> tuple[HistoryRow, ...]:
        cases = self._get("review_cases", {"owner_id": f"eq.{user_id}", "id": f"neq.{case_id}", "select": "id,title",
                                           "order": "created_at.desc", "limit": str(_HISTORY_CASES)})
        if not cases:
            return ()
        titles = {c["id"]: c["title"] for c in cases}
        requirements = self._get("requirements", {"case_id": f"in.({','.join(titles)})",
                                                  "select": "id,req_code,text_original,case_id"})
        if not requirements:
            return ()
        by_id = {r["id"]: r for r in requirements}
        confirmations = self._get("confirmations", {"requirement_id": f"in.({','.join(by_id)})", "kind": "eq.verdict_confirmed",
                                                    "select": "requirement_id,confirmed_verdict,confirmed_reasons,confirmed_at"})
        return tuple(
            HistoryRow(titles[by_id[c["requirement_id"]]["case_id"]], by_id[c["requirement_id"]]["req_code"],
                       by_id[c["requirement_id"]]["text_original"], c["confirmed_verdict"],
                       tuple(c.get("confirmed_reasons") or ()), c["confirmed_at"])
            for c in confirmations if c["requirement_id"] in by_id
        )

    def _get(self, table: str, query: dict) -> list:
        try:
            return self.rest.call("GET", f"/rest/v1/{table}", query=query) or []
        except RestError as error:
            raise StoreFailed(f"챗봇 맥락 읽기({table})", error.detail) from None


class SupabaseChatLog:
    def __init__(self, rest: SupabaseRest, today_start: Callable[[], str]) -> None:
        self.rest, self.today_start = rest, today_start

    def count_today(self, user_id: str) -> int:
        rows = self._call("GET", {"user_id": f"eq.{user_id}", "created_at": f"gte.{self.today_start()}", "select": "id"})
        return len(rows or [])

    def record(self, case_id: str, user_id: str, question: str, answer: ChatAnswer | None, status: str) -> None:
        body = {"case_id": case_id, "user_id": user_id, "question": question, "status": status,
                "answer": answer.answer if answer else None, "steps": answer.steps if answer else [],
                "sources": answer.sources if answer else []}
        self._call("POST", None, body)

    def _call(self, method: str, query: dict | None, body: dict | None = None):
        try:
            return self.rest.call(method, "/rest/v1/chat_messages", query=query, body=body)
        except RestError as error:
            raise StoreFailed("챗봇 기록(chat_messages)", error.detail) from None


def _latest_version(rows: list[dict]) -> list[dict]:
    """새 판이 들어와도 앞 판 행은 이력으로 남는다. 챗봇도 엔진처럼 가장 최신 판만 쓴다(판 칸은 빼고 넘긴다)."""
    latest = max((row.get("version_label") or "" for row in rows), default="")
    return [{k: v for k, v in row.items() if k != "version_label"} for row in rows if (row.get("version_label") or "") == latest]
