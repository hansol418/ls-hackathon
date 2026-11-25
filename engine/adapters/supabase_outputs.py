"""결과물에 쓸 검토 건 스냅숏을 Supabase에서 읽는다(Spec-outputs). OutputSource 구현.

가장 최근 **성공한** 실행의 판정·짝만 쓰고, 확정 이력은 그 검토 건 요구사항 전체에서 읽는다(현재 판정 계산은 usecase).
"""

from engine.adapters.supabase_rest import RestError, SupabaseRest
from engine.usecases.case_outputs import NoAnalysisYet
from engine.usecases.case_ports import StoreFailed
from engine.usecases.outputs import CaseSnapshot, ConfirmationRow, MatchRow, RequirementRow, TestRow, VerdictRow

_CONFIRMATION_COLUMNS = ("requirement_id,kind,confirmed_verdict,confirmed_reasons,confirmed_missing_conditions,"
                         "reuse_acceptance,confirmed_by,confirmed_at,profiles(display_name)")


class SupabaseOutputSource:
    def __init__(self, rest: SupabaseRest) -> None:
        self.rest = rest

    def snapshot(self, case_id: str) -> CaseSnapshot:
        case = self._get("review_cases", {"id": f"eq.{case_id}", "select": "id,title,kind"})[0]
        runs = self._get("analysis_runs", {"case_id": f"eq.{case_id}", "status": "eq.succeeded",
                                           "select": "id,started_at", "order": "started_at.desc", "limit": "1"})
        if not runs:
            raise NoAnalysisYet(case_id)
        run = runs[0]
        requirements = self._get("requirements", {"case_id": f"eq.{case_id}", "select":
                                 "id,req_code,text_original,category,source_location,excluded_at,supersedes_id"})
        tests = self._get("test_items", {"case_id": f"eq.{case_id}", "select": "id,test_code,text_original,source_location"})
        verdicts = self._get("verdicts", {"run_id": f"eq.{run['id']}", "select":
                             "requirement_id,verdict,reasons,missing_conditions,explanation,risk,supplementary_test,evidence"})
        matches = self._get("matches", {"run_id": f"eq.{run['id']}", "select": "requirement_id,test_item_id,confidence"})
        ids = ",".join(r["id"] for r in requirements)
        confirmations = self._get("confirmations", {"requirement_id": f"in.({ids})", "select": _CONFIRMATION_COLUMNS}) if ids else []
        return CaseSnapshot(
            case["id"], case["title"], case["kind"], run["started_at"], _requirements(requirements),
            tuple(TestRow(t["id"], t["test_code"], t["text_original"], t.get("source_location") or {}) for t in tests),
            tuple(_verdict(v) for v in verdicts),
            tuple(MatchRow(m["requirement_id"], m["test_item_id"], m["confidence"]) for m in matches),
            tuple(_confirmation(c) for c in confirmations),
        )

    def _get(self, table: str, query: dict) -> list:
        try:
            return self.rest.call("GET", f"/rest/v1/{table}", query=query) or []
        except RestError as error:
            raise StoreFailed(f"결과물 읽기({table})", error.detail) from None


def _requirements(rows: list) -> tuple[RequirementRow, ...]:
    replaced = {r["supersedes_id"] for r in rows if r.get("supersedes_id")}
    return tuple(
        RequirementRow(r["id"], r["req_code"], r["text_original"], r.get("category"), r.get("source_location") or {},
                       r.get("excluded_at") is not None, r["id"] in replaced)
        for r in rows
    )


def _verdict(row: dict) -> VerdictRow:
    evidence = row.get("evidence") or {}
    return VerdictRow(row["requirement_id"], row["verdict"], tuple(row.get("reasons") or ()),
                      tuple(row.get("missing_conditions") or ()), row.get("explanation"), row.get("risk"),
                      tuple(row.get("supplementary_test") or ()), tuple(evidence.get("used_test_item_ids") or ()))


def _confirmation(row: dict) -> ConfirmationRow:
    name = (row.get("profiles") or {}).get("display_name") or row["confirmed_by"]
    return ConfirmationRow(row["requirement_id"], row["kind"], row.get("confirmed_verdict"),
                           tuple(row.get("confirmed_reasons") or ()), tuple(row.get("confirmed_missing_conditions") or ()),
                           row.get("reuse_acceptance"), name, row["confirmed_at"])
