"""Vercel Python 함수 진입점. 화면(Next.js)은 /api/py/* 요청을 이 앱으로 보낸다.

분석은 단계별로 나눠 부른다(Vercel Hobby 함수 실행 상한 300초, 2026-11-25 실측·결정):
extract(문서 → 요구·시험 항목) → match(짝) → judge(판정, AI 없음) → explain(설명). 화면은 판정을 먼저 보여 준다.
"""

from dataclasses import asdict
from typing import Literal
from pathlib import Path
from urllib.parse import quote

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from engine.adapters import analysis_json as out
from engine.adapters.ai_factory import build_asker, build_test_cache, cache_tag
from engine.adapters.ai_fallback import FallbackAsker
from engine.adapters.ai_ports import AiExplainer, AiExtractor, AiMatcher
from engine.adapters.analyze_request import BadDocumentInput, ExtractRequest, RequirementsExtractRequest, TestsExtractRequest
from engine.adapters.contract_json import verdict_to_json
from engine.adapters.env_settings import SettingMissing, load_dotenv
from engine.adapters.judge_request import JudgeRequest
from engine.adapters.readers import FileDocumentReader
from engine.adapters.excel_outputs import outputs_to_xlsx
from engine.adapters.members_api import register_members
from engine.adapters.chat_factory import build_chat_deps
from engine.adapters.save_factory import StoreSettingsMissing, build_output_deps, build_save_deps
from engine.domain.codes import RULE_VERSION
from engine.usecases.analyze import AnalysisFailed, VerdictRecord, explain_records, match_items
from engine.usecases.extraction import extract_all, extract_requirements_only, extract_tests_only
from engine.usecases.judge_only import InvalidJudgeInput, judge_extracted
from engine.usecases.case_ports import AnalysisExists, AuthRequired, CaseNotFound, DocumentsInvalid, StoreFailed
from engine.usecases.ports import EnginePorts
from engine.usecases.case_outputs import NoAnalysisYet, OutputDeps, case_outputs
from engine.usecases.chat import ChatDeps, ChatLimitReached, ChatTurn, EmptyQuestion, ask
from engine.usecases.reanalyze import reanalyze_and_save
from engine.usecases.save_analysis import SaveDeps, analyze_and_save

# 경로에 /api/py 접두어를 붙이는 이유: Vercel에서 rewrite된 요청이 원래 경로를 그대로 가지고 들어오고,
# Next.js 자체의 /api 경로와 겹치지 않게 하기 위해서다.
app = FastAPI(docs_url="/api/py/docs", openapi_url="/api/py/openapi.json")
register_members(app)
ROOT = Path(__file__).resolve().parents[1]
_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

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


@app.exception_handler(StoreSettingsMissing)
def _store_settings_missing(_: Request, error: StoreSettingsMissing) -> JSONResponse:
    return _error(500, "STORE_SETTINGS_MISSING", "서버 환경변수", (str(error), "Supabase 서버 설정을 넣고 다시 배포해 주세요."))


@app.exception_handler(AuthRequired)
def _auth_required(_: Request, error: AuthRequired) -> JSONResponse:
    return _error(401, "AUTH_REQUIRED", "Authorization 머리글", (str(error), "화면에서 다시 로그인한 뒤 분석을 눌러 주세요."))


@app.exception_handler(CaseNotFound)
def _case_not_found(_: Request, error: CaseNotFound) -> JSONResponse:
    return _error(404, "CASE_NOT_FOUND", "case_id", ("검토 건이 없거나 접근할 수 없습니다", "검토 건 목록에서 다시 골라 주세요."))


@app.exception_handler(AnalysisExists)
def _analysis_exists(_: Request, error: AnalysisExists) -> JSONResponse:
    hint = ("대조 결과 탭의 \"다시 분석\" 버튼을 눌러 주세요." if error.status == "succeeded"
            else "끝날 때까지 잠시 기다려 주세요. 보통 20초 안팎이고, 끝나면 결과가 저절로 뜹니다.")
    return _error(409, "ANALYSIS_EXISTS", error.status, (str(error), hint))


@app.exception_handler(DocumentsInvalid)
def _documents_invalid(_: Request, error: DocumentsInvalid) -> JSONResponse:
    return _error(400, "DOCUMENTS_INVALID", "documents", (str(error), "요구 문서 하나와 시험 문서를 올린 뒤 다시 눌러 주세요."))


@app.exception_handler(StoreFailed)
def _store_failed(_: Request, error: StoreFailed) -> JSONResponse:
    return _error(503, "STORE_FAILED", error.where, (error.cause, "잠시 뒤 다시 눌러 주세요. 계속되면 Supabase 상태를 확인해 주세요."))


@app.exception_handler(NoAnalysisYet)
def _no_analysis(_: Request, error: NoAnalysisYet) -> JSONResponse:
    return _error(409, "NO_ANALYSIS", "case_id", ("성공한 분석이 없어 결과물을 만들 판정이 없습니다", "먼저 분석을 실행해 주세요."))


@app.exception_handler(ChatLimitReached)
def _chat_limit(_: Request, error: ChatLimitReached) -> JSONResponse:
    return _error(429, "CHAT_LIMIT", "오늘 질문 수", (str(error), "내일 다시 물어 주세요."))


@app.exception_handler(EmptyQuestion)
def _empty_question(_: Request, error: EmptyQuestion) -> JSONResponse:
    return _error(400, "INPUT_INVALID", "body.question", (str(error), "질문을 적어 다시 보내 주세요."))


def engine_ports() -> tuple[EnginePorts, FallbackAsker]:
    """요청마다 AI 호출기를 만든다. 로컬은 .env를 읽고, 배포는 Vercel 환경변수를 쓴다. 시험에서는 가짜로 바꿔 끼운다."""
    load_dotenv(ROOT / ".env")
    asker = build_asker()
    ports = EnginePorts(
        FileDocumentReader(), AiExtractor(asker), AiMatcher(asker), AiExplainer(asker),
        build_test_cache(), cache_tag(asker), providers=asker,
    )
    return ports, asker


def save_deps() -> SaveDeps:
    """분석 결과 저장 부품. 로컬은 .env, 배포는 Vercel 환경변수. 시험에서는 가짜로 바꿔 끼운다."""
    load_dotenv(ROOT / ".env")
    return build_save_deps()


def output_deps() -> OutputDeps:
    """결과물 부품(Supabase만). 시험에서는 가짜로 바꿔 끼운다."""
    load_dotenv(ROOT / ".env")
    return build_output_deps()


def chat_deps() -> ChatDeps:
    """챗봇 부품(Claude + Supabase). 시험에서는 가짜로 바꿔 끼운다."""
    load_dotenv(ROOT / ".env")
    return build_chat_deps()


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


@app.post("/api/py/cases/{case_id}/analyze")
def analyze_case(case_id: str, authorization: str | None = Header(default=None),
                 deps: SaveDeps = Depends(save_deps)) -> JSONResponse:
    """검토 건 분석을 서버에서 끝까지 돌리며 단계마다 저장한다(Spec-save-results). 화면은 그동안 저장된 표를 읽는다."""
    outcome = analyze_and_save(case_id, _bearer(authorization), deps)
    return JSONResponse({"run_id": outcome.run_id, "status": "succeeded", "counts": outcome.counts, "ai": deps.ai_summary()})


@app.post("/api/py/cases/{case_id}/reanalyze")
def reanalyze_case(case_id: str, authorization: str | None = Header(default=None),
                   deps: SaveDeps = Depends(save_deps)) -> JSONResponse:
    """다시 분석(ERD 0009): 지금 요구사항·시험 항목으로 짝·판정·설명만 새 실행으로. 첫 분석 전이면 409 NO_ANALYSIS."""
    outcome = reanalyze_and_save(case_id, _bearer(authorization), deps)
    return JSONResponse({"run_id": outcome.run_id, "status": "succeeded", "counts": outcome.counts, "ai": deps.ai_summary()})


@app.get("/api/py/cases/{case_id}/outputs")
def case_outputs_json(case_id: str, authorization: str | None = Header(default=None),
                      deps: OutputDeps = Depends(output_deps)) -> JSONResponse:
    """결과물(Compliance Matrix, DR 요약, 보완 시험 계획 초안)을 화면용 JSON으로(Spec-outputs FR-307)."""
    return JSONResponse(asdict(case_outputs(case_id, _bearer(authorization), deps)))


@app.get("/api/py/cases/{case_id}/outputs.xlsx")
def case_outputs_xlsx(case_id: str, authorization: str | None = Header(default=None),
                      deps: OutputDeps = Depends(output_deps)) -> Response:
    """세 결과물을 Excel 파일 하나(시트 셋)로(Spec-outputs FR-306)."""
    outputs = case_outputs(case_id, _bearer(authorization), deps)
    name = quote(f"{outputs.title}-결과물.xlsx")
    return Response(outputs_to_xlsx(outputs), media_type=_XLSX,
                    headers={"Content-Disposition": f"attachment; filename=\"outputs.xlsx\"; filename*=UTF-8''{name}"})


class ChatTurnIn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str
    history: list[ChatTurnIn] = []


@app.post("/api/py/cases/{case_id}/chat")
def case_chat(case_id: str, body: ChatRequest, authorization: str | None = Header(default=None),
              deps: ChatDeps = Depends(chat_deps)) -> JSONResponse:
    """업무 위키 챗봇(LangGraph ReAct, Spec-chatbot). 판정을 바꾸지 못하고 근거와 함께 답한다(IA CHAT-01)."""
    history = [ChatTurn(turn.role, turn.content) for turn in body.history]
    result = ask(case_id, _bearer(authorization), body.question, history, deps)
    return JSONResponse({"answer": result.answer, "sources": result.sources, "steps": result.steps})


def _bearer(authorization: str | None) -> str | None:
    return authorization[7:] if authorization and authorization.lower().startswith("bearer ") else None
