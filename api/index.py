"""Vercel Python 함수 진입점. 화면(Next.js)은 /api/py/* 요청을 이 앱으로 보낸다."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from engine.adapters.contract_json import verdict_to_json
from engine.adapters.judge_request import JudgeRequest
from engine.domain.codes import RULE_VERSION
from engine.usecases.judge_only import InvalidJudgeInput, judge_extracted

# 경로에 /api/py 접두어를 붙이는 이유: Vercel에서 rewrite된 요청이 원래 경로를 그대로 가지고 들어오고,
# Next.js 자체의 /api 경로와 겹치지 않게 하기 위해서다.
app = FastAPI(docs_url="/api/py/docs", openapi_url="/api/py/openapi.json")

_INPUT_HINT = "요청 JSON이 판정결과-모양.md 3·4절(요구사항·시험 항목·짝)의 모양과 같은지 확인하세요."


def _error(code: str, where: str, cause: str, hint: str) -> JSONResponse:
    return JSONResponse(status_code=400, content={"error": {"code": code, "where": where, "cause": cause, "hint": hint}})


@app.exception_handler(RequestValidationError)
def _invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
    first = error.errors()[0]
    where = ".".join(str(part) for part in first.get("loc", ()))
    return _error("INPUT_INVALID", where, first.get("msg", "요청 모양이 맞지 않음"), _INPUT_HINT)


@app.get("/api/py/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/py/judge")
def judge(body: JudgeRequest) -> JSONResponse:
    requirements, test_items, match_results = body.to_domain()
    try:
        judged = judge_extracted(requirements, test_items, match_results)
    except InvalidJudgeInput as error:
        return _error("INPUT_INVALID", f"body.{error.where}", error.cause, _INPUT_HINT)
    sources = {r.requirement_id: r.source for r in body.requirements}
    verdicts = []
    for row in judged:
        payload = {"source": sources.get(row.verdict.requirement_id)}
        payload |= verdict_to_json(row.verdict, row.bulk_exclude_reasons)
        payload["candidates"] = [{"test_item_id": m.test_item_id, "confidence": m.confidence} for m in row.candidates]
        verdicts.append(payload)
    return JSONResponse({"case_kind": body.case_kind, "rule_version": RULE_VERSION, "verdicts": verdicts})
