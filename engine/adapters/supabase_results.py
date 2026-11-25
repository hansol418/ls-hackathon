"""분석 실행·요구사항·시험 항목·짝·판정·설명 저장과 실패 정리(Spec-save-results FR-202~206·209·211). ResultStore 구현.

행 모양은 ERD 4절과 같고, 조건·출처는 API 응답과 같은 계약 JSON(analysis_json)을 쓴다. 판정에 쓴 시험 항목과 메모는
verdicts에 칸이 없어 evidence에 담는다(Spec Q-1 결정).
"""

from collections.abc import Callable, Mapping, Sequence

from engine.adapters.analysis_json import explanation_to_json, requirement_to_json, test_item_to_json
from engine.adapters.contract_json import verdict_to_json
from engine.adapters.stored_records import live_inputs
from engine.adapters.supabase_rest import RestError, SupabaseRest
from engine.usecases.case_outputs import NoAnalysisYet
from engine.usecases.case_ports import AnalysisExists, CaseToAnalyze, LiveInputs, RunInfo, SavedRows, StoreFailed
from engine.usecases.ports import MatchResult
from engine.usecases.records import RequirementRecord, TestItemRecord, VerdictRecord

_RETURN_ROWS = {"Prefer": "return=representation"}


class SupabaseResultStore:
    def __init__(self, rest: SupabaseRest, now: Callable[[], str]) -> None:
        self.rest, self.now = rest, now

    def start_run(self, case_id: str, info: RunInfo) -> str:
        row = {"case_id": case_id, "status": "running", "rule_version": info.rule_version,
               "prompt_version": info.prompt_version, "model_name": info.model_name, "step_log": []}
        try:
            created = self.rest.call("POST", "/rest/v1/analysis_runs", body=row, headers=_RETURN_ROWS)
        except RestError as error:
            if error.status == 409:  # 검토 건마다 진행 중·성공 실행 하나(0006 부분 유일 인덱스)
                raise AnalysisExists(self._active_status(case_id)) from None
            raise StoreFailed("분석 실행 만들기(analysis_runs)", error.detail) from None
        return created[0]["id"]

    def log_steps(self, run_id: str, steps: Sequence[dict]) -> None:
        self._call("단계 기록(analysis_runs)", "PATCH", "/rest/v1/analysis_runs", query={"id": f"eq.{run_id}"},
                   body={"step_log": list(steps)})

    def save_extraction(self, case: CaseToAnalyze, requirements: Sequence[RequirementRecord],
                        test_items: Sequence[TestItemRecord]) -> SavedRows:
        requirement_doc = next(d.row_id for d in case.documents if d.side == "requirement")
        test_docs = {d.document_number: d.row_id for d in case.documents if d.side == "test"}
        requirement_rows = [_requirement_row(case.case_id, requirement_doc, r) for r in requirements]
        test_rows = [_test_item_row(case.case_id, test_docs, t) for t in test_items]
        saved_requirements = self._insert("requirements", requirement_rows, "req_code")
        saved_tests = self._insert("test_items", test_rows, "test_code")
        return SavedRows(saved_requirements, saved_tests)

    def save_judgement(self, run_id: str, verdicts: Sequence[VerdictRecord], matches: Mapping[str, MatchResult],
                       rows: SavedRows) -> Mapping[str, str]:
        match_rows = [
            {"run_id": run_id, "requirement_id": rows.requirements[rid], "test_item_id": rows.test_items[m.test_item_id],
             "confidence": m.confidence}
            for rid, result in matches.items() if rid in rows.requirements
            for m in result.matches if m.test_item_id in rows.test_items
        ]
        if match_rows:
            self._call("짝 저장(matches)", "POST", "/rest/v1/matches", body=match_rows)
        verdict_rows = [_verdict_row(run_id, rows.requirements[v.verdict.requirement_id], v) for v in verdicts]
        saved = self._call("판정 저장(verdicts)", "POST", "/rest/v1/verdicts", body=verdict_rows, headers=_RETURN_ROWS)
        code_of = {row_id: code for code, row_id in rows.requirements.items()}
        return {code_of[row["requirement_id"]]: row["id"] for row in saved or []}

    def save_explanations(self, verdicts: Sequence[VerdictRecord], verdict_rows: Mapping[str, str]) -> None:
        for record in verdicts:
            explanation = explanation_to_json(record.explanation)
            if explanation is None or record.verdict.requirement_id not in verdict_rows:
                continue
            body = {"explanation": explanation["text"], "risk": explanation["risk"],
                    "supplementary_test": explanation["supplementary_test"]}
            self._call("설명 저장(verdicts)", "PATCH", "/rest/v1/verdicts",
                       query={"id": f"eq.{verdict_rows[record.verdict.requirement_id]}"}, body=body)

    def finish_run(self, run_id: str, status: str, steps: Sequence[dict], ai: Mapping[str, object]) -> None:
        body = {"status": status, "step_log": list(steps), "finished_at": self.now(),
                "ai_provider": ",".join(ai.get("providers_used") or []) or None, "ai_switch_reason": ai.get("switch_reason")}
        self._call("분석 실행 마무리(analysis_runs)", "PATCH", "/rest/v1/analysis_runs", query={"id": f"eq.{run_id}"}, body=body)

    def discard_case_results(self, case_id: str) -> None:
        """짝·판정은 요구사항·시험 항목 FK(on delete cascade)로 함께 지워진다. 첫 분석만 다루니 확정 이력은 없다."""
        self._call("실패 정리(requirements)", "DELETE", "/rest/v1/requirements",
                   query={"case_id": f"eq.{case_id}", "origin": "eq.ai"})
        self._call("실패 정리(test_items)", "DELETE", "/rest/v1/test_items", query={"case_id": f"eq.{case_id}"})

    def has_succeeded_run(self, case_id: str) -> bool:
        return bool(self._succeeded(case_id))

    def live_inputs(self, case_id: str) -> LiveInputs:
        if not self._succeeded(case_id):
            raise NoAnalysisYet(case_id)
        requirements = self._call("요구사항 읽기(requirements)", "GET", "/rest/v1/requirements", query={
            "case_id": f"eq.{case_id}", "order": "req_code",
            "select": "id,req_code,origin,category,text_original,source_location,conditions,excluded_at,supersedes_id"})
        tests = self._call("시험 항목 읽기(test_items)", "GET", "/rest/v1/test_items", query={
            "case_id": f"eq.{case_id}", "order": "test_code", "select": "id,test_code,text_original,result,source_location,conditions"})
        return live_inputs(requirements or [], tests or [])

    def discard_run(self, run_id: str) -> None:
        """다시 분석 실패: 이 실행의 짝·판정만 지운다. 요구사항·시험 항목·확정 이력은 그대로 둔다(ERD 0009)."""
        self._call("실패 정리(matches)", "DELETE", "/rest/v1/matches", query={"run_id": f"eq.{run_id}"})
        self._call("실패 정리(verdicts)", "DELETE", "/rest/v1/verdicts", query={"run_id": f"eq.{run_id}"})

    def _succeeded(self, case_id: str) -> list:
        return self._call("분석 실행 읽기(analysis_runs)", "GET", "/rest/v1/analysis_runs", query={
            "case_id": f"eq.{case_id}", "status": "eq.succeeded", "select": "id", "limit": "1"}) or []

    def _active_status(self, case_id: str) -> str:
        rows = self._call("분석 실행 읽기(analysis_runs)", "GET", "/rest/v1/analysis_runs",
                          query={"case_id": f"eq.{case_id}", "status": "in.(running,succeeded)", "select": "status"})
        return rows[0]["status"] if rows else "running"

    def _insert(self, table: str, rows: list[dict], code_column: str) -> dict[str, str]:
        if not rows:
            return {}
        saved = self._call(f"{table} 저장", "POST", f"/rest/v1/{table}", body=rows, headers=_RETURN_ROWS)
        return {row[code_column]: row["id"] for row in saved or []}

    def _call(self, where: str, method: str, path: str, **kwargs):
        try:
            return self.rest.call(method, path, **kwargs)
        except RestError as error:
            raise StoreFailed(where, error.detail) from None


def _requirement_row(case_id: str, document_row: str, record: RequirementRecord) -> dict:
    contract = requirement_to_json(record)
    return {"case_id": case_id, "document_id": document_row, "origin": "ai", "req_code": contract["requirement_id"],
            "category": contract["category"], "text_original": contract["text_original"],
            "source_location": contract["source"], "conditions": contract["conditions"]}


def _test_item_row(case_id: str, test_docs: Mapping[str, str], record: TestItemRecord) -> dict:
    contract = test_item_to_json(record)
    document_row = test_docs.get(record.source.document_id) or next(iter(test_docs.values()))
    return {"case_id": case_id, "document_id": document_row, "test_code": contract["test_item_id"],
            "text_original": contract["text_original"], "result": contract["result"],
            "source_location": contract["source"], "conditions": contract["conditions"]}


def _verdict_row(run_id: str, requirement_row: str, record: VerdictRecord) -> dict:
    contract = verdict_to_json(record.verdict, record.bulk_exclude_reasons)
    return {"run_id": run_id, "requirement_id": requirement_row, "verdict": contract["verdict"],
            "reasons": contract["reasons"], "missing_conditions": contract["missing_conditions"],
            "bulk_exclude_reasons": contract["bulk_exclude_reasons"],
            "evidence": {"used_test_item_ids": contract["used_test_item_ids"], "notes": contract["notes"]}}
