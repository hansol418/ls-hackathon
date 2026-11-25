"""Vercel Python 함수 진입점. 화면(Next.js)은 /api/py/* 요청을 이 앱으로 보낸다.

분석은 단계별로 나눠 부른다(Vercel Hobby 함수 실행 상한 300초, 2026-11-25 실측·결정):
extract(문서 → 요구·시험 항목) → match(짝) → judge(판정, AI 없음) → explain(설명). 화면은 판정을 먼저 보여 준다.
"""

from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from engine.adapters import analysis_json as out
from engine.adapters.ai_factory import build_asker, build_test_cache, cache_tag
from engine.adapters.ai_fallback import FallbackAsker
from engine.adapters.ai_ports import AiExplainer, AiExtractor, AiMatcher
from engine.adapters.analyze_request import BadDocumentInput, ExtractRequest, RequirementsExtractRequest, TestsExtractRequest
from engine.adapters.contract_json import verdict_to_json
from engine.adapters.env_settings import SettingMissing, load_dotenv
from engine.adapters.judge_request import JudgeRequest
from engine.adapters.readers import FileDocumentReader
from engine.domain.codes import RULE_VERSION
from engine.usecases.analyze import AnalysisFailed, VerdictRecord, explain_records, match_items
from engine.usecases.extraction import extract_all, extract_requirements_only, extract_tests_only
from engine.usecases.judge_only import InvalidJudgeInput, judge_extracted
from engine.usecases.ports import EnginePorts

# 경로에 /api/py 접두어를 붙이는 이유: Vercel에서 rewrite된 요청이 원래 경로를 그대로 가지고 들어오고,
# Next.js 자체의 /api 경로와 겹치지 않게 하기 위해서다.
app = FastAPI(docs_url="/api/py/docs", openapi_url="/api/py/openapi.json")
ROOT = Path(__file__).resolve().parents[1]

_INPUT_HINT = "요청 JSON이 판정결과-모양.md 3·4절(요구사항·시험 항목·짝)의 모양과 같은지 확인하세요."


def _error(status: int, code: str, where: str, cause_and_hint: tuple[str, str]) -> JSONResponse:
    cause, hint = cause_and_hint
    return JSONResponse(status_code=status, content={"error": {"code": code, "where": where, "cause": cause, "hint": hint}})


@app.exception_handler(RequestValidationError)
def _invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
    first = error.errors()[0]
    where = ".".join(str(part) for part in first.get("loc", ()))
    return _error(400, "INPUT_INVALID", where, (first.get("msg", "요청 모양이 맞지 않음"), _INPUT_HINT))


@app.exception_handler(InvalidJudgeInput)
def _invalid_judge_input(_: Request, error: InvalidJudgeInput) -> JSONResponse:
    return _error(400, "INPUT_INVALID", f"body.{error.where}", (error.cause, _INPUT_HINT))


@app.exception_handler(BadDocumentInput)
def _bad_document(_: Request, error: BadDocumentInput) -> JSONResponse:
    return _error(400, "INPUT_INVALID", error.where, (error.cause, "파일을 base64로 바꿔 content_base64에 넣어 주세요."))


@app.exception_handler(AnalysisFailed)
def _analysis_failed(_: Request, error: AnalysisFailed) -> JSONResponse:
    return _error(502, "AI_FAILED", error.stage, (error.cause, error.hint))


@app.exception_handler(SettingMissing)
def _setting_missing(_: Request, error: SettingMissing) -> JSONResponse:
    return _error(500, "AI_SETTINGS_MISSING", "서버 환경변수", (str(error), "로컬은 .env, 배포는 Vercel 환경변수에 AI 설정을 넣어 주세요."))


def engine_ports() -> tuple[EnginePorts, FallbackAsker]:
    """요청마다 AI 호출기를 만든다. 로컬은 .env를 읽고, 배포는 Vercel 환경변수를 쓴다. 시험에서는 가짜로 바꿔 끼운다."""
    load_dotenv(ROOT / ".env")
    asker = build_asker()
    ports = EnginePorts(
        FileDocumentReader(), AiExtractor(asker), AiMatcher(asker), AiExplainer(asker),
        build_test_cache(), cache_tag(asker), providers=asker,
    )
    return ports, asker


@app.get("/api/py/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/py/analyze/extract")
def analyze_extract(body: ExtractRequest, engine: tuple = Depends(engine_ports)) -> JSONResponse:
    ports, asker = engine
    requirements, test_items, errors = extract_all(body.to_domain(), ports)
    return JSONResponse({
        "case_kind": body.case_kind,
        "requirements": [out.requirement_to_json(r) for r in requirements],
        "test_items": [out.test_item_to_json(t) for t in test_items],
        "document_errors": [out.document_error_to_json(e) for e in errors],
        "ai": out.ai_to_json(asker),
    })


@app.post("/api/py/analyze/extract/requirements")
def analyze_extract_requirements(body: RequirementsExtractRequest, engine: tuple = Depends(engine_ports)) -> JSONResponse:
    """요구 문서만 읽기(엔진 속도 2차 FR-110). 화면은 아래 시험 문서 읽기와 동시에 보내고 요구사항부터 띄운다."""
    ports, asker = engine
    requirements, errors = extract_requirements_only(body.to_domain(), ports)
    return JSONResponse({
        "case_kind": body.case_kind,
        "requirements": [out.requirement_to_json(r) for r in requirements],
        "document_errors": [out.document_error_to_json(e) for e in errors],
        "ai": out.ai_to_json(asker),
    })


@app.post("/api/py/analyze/extract/tests")
def analyze_extract_tests(body: TestsExtractRequest, engine: tuple = Depends(engine_ports)) -> JSONResponse:
    """시험 문서만 읽기(FR-111). 처음 보는 성적서는 오래 걸리고, 저장된 성적서는 AI를 부르지 않는다."""
    ports, asker = engine
    test_items, errors = extract_tests_only(body.to_domain(), ports)
    return JSONResponse({
        "case_kind": body.case_kind,
        "test_items": [out.test_item_to_json(t) for t in test_items],
        "document_errors": [out.document_error_to_json(e) for e in errors],
        "ai": out.ai_to_json(asker),
    })


@app.post("/api/py/analyze/match")
def analyze_match(body: JudgeRequest, engine: tuple = Depends(engine_ports)) -> JSONResponse:
    ports, asker = engine
    requirements, test_items, _ = body.to_domain()
    results = match_items(ports, requirements, test_items)
    order = [r.requirement_id for r in requirements]
    return JSONResponse({"matches": out.matches_to_json(results, order), "ai": out.ai_to_json(asker)})


@app.post("/api/py/judge")
def judge(body: JudgeRequest) -> JSONResponse:
    requirements, test_items, match_results = body.to_domain()
    judged = judge_extracted(requirements, test_items, match_results)
    sources = {r.requirement_id: r.source for r in body.requirements}
    verdicts = []
    for row in judged:
        payload = {"source": sources.get(row.verdict.requirement_id)}
        payload |= verdict_to_json(row.verdict, row.bulk_exclude_reasons)
        payload["candidates"] = [{"test_item_id": m.test_item_id, "confidence": m.confidence} for m in row.candidates]
        verdicts.append(payload)
    return JSONResponse({"case_kind": body.case_kind, "rule_version": RULE_VERSION, "verdicts": verdicts})


@app.post("/api/py/analyze/explain")
def analyze_explain(body: JudgeRequest, engine: tuple = Depends(engine_ports)) -> JSONResponse:
    """판정은 규칙이라 같은 입력이면 같다. 서버가 판정을 다시 계산한 뒤 충족이 아닌 것에 설명을 붙인다."""
    ports, asker = engine
    requirements, test_items, match_results = body.to_domain()
    judged = judge_extracted(requirements, test_items, match_results)
    records = [VerdictRecord(row.verdict, row.bulk_exclude_reasons, row.candidates, None) for row in judged]
    explained = explain_records(ports, requirements, test_items, records)
    rows = [
        {"requirement_id": r.verdict.requirement_id, "explanation": out.explanation_to_json(r.explanation),
         "explanation_note": r.explanation_note}
        for r in explained
    ]
    return JSONResponse({"explanations": rows, "ai": out.ai_to_json(asker)})
