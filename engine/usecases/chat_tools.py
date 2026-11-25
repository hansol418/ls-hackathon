"""챗봇 도구 본체(Spec-chatbot FR-402·403·406). 모두 읽기 전용이고, 질문한 사람의 맥락(ChatContext)만 본다.

LS 특강 원칙: 글은 검색(문서 검색·이력 검색), 숫자는 조회(기준표·매트릭스). 판정을 바꾸는 도구는 두지 않는다(IA CHAT-01).
결과는 근거로 쓸 번호·출처를 늘 함께 돌려준다(FR-405). LangGraph는 모른다(어댑터가 감싼다).
"""

import re
from datetime import datetime, timedelta, timezone
from dataclasses import asdict, dataclass

from engine.usecases.outputs import CaseOutputs, MatrixRow, TestRow

READ_ONLY_TOOLS = ("search_documents", "lookup_requirement", "list_requirements", "lookup_test_item",
                   "lookup_criteria", "search_history", "explain_reason")
_NO_ANALYSIS = "이 검토 건은 아직 분석 결과가 없습니다. 분석을 먼저 실행해야 판정·근거를 답할 수 있습니다."
_KST = timezone(timedelta(hours=9))
_LIMIT = 8

REASON_MEANING = {
    "condition_subset": "조건 일부: 요구 조건의 일부(예: 범위 한쪽 끝, 축 일부)만 시험했다.",
    "below_criteria": "기준값 미달: 시험 값이 요구 기준보다 약하다(예: 시간·횟수·전압이 모자람).",
    "method_mismatch": "검증 방법 불일치: 요구는 시험인데 해석·검사로 확인했다.",
    "insufficient_samples": "표본 수 부족: 시료 수가 요구보다 적다.",
    "value_missing": "값 없음: 비교할 값이 문서에 없거나 결과가 기록되지 않아 판단할 수 없다.",
    "unit_unconvertible": "단위 변환 불가: 단위 종류가 달라 비교할 수 없다(예: 교류 Vrms ↔ 직류 VDC).",
    "edition_incomparable": "규격판 다름: 요구가 정한 규격판과 시험의 규격판이 달라 그대로 비교할 수 없다.",
    "low_match_confidence": "짝 확신도 낮음: 이 요구에 맞는 시험인지 확신이 낮아 사람이 확인해야 한다.",
    "method_unspecified": "검증 방법 미정: 요구가 검증 방법을 정하지 않았고 시험으로 확인한 행도 없다.",
    "unreadable": "읽지 못함: 문서를 읽을 수 없었다(스캔 PDF 등).",
}


@dataclass(frozen=True)
class CriterionRow:
    part_family: str
    standard: str
    clause: str
    condition_key: str
    min: float | None
    min_inclusive: bool | None
    max: float | None
    max_inclusive: bool | None
    value: float | None
    unit: str | None
    source_url: str | None
    evidence_level: str


@dataclass(frozen=True)
class HistoryRow:
    """같은 사용자의 다른 검토 건에서 확정한 판정."""

    case_title: str
    requirement_code: str
    requirement_text: str
    confirmed_verdict: str
    reasons: tuple[str, ...]
    confirmed_at: str


@dataclass(frozen=True)
class ChatContext:
    outputs: CaseOutputs | None  # 분석 전이면 None
    tests: tuple[TestRow, ...]
    criteria: tuple[CriterionRow, ...]
    history: tuple[HistoryRow, ...]


def search_documents(context: ChatContext, query: str) -> dict:
    """요구·시험 원문 단어 검색. 한국어 질문이면 영어 검색어도 함께 넣어 부르게 한다(지시문)."""
    terms = _terms(query)
    rows = [("requirement", r.code, r.text, r.source) for r in (context.outputs.matrix if context.outputs else ())]
    rows += [("test_item", t.code, t.text, t.source) for t in context.tests]
    scored = sorted(((_score(terms, text), kind, code, text, source) for kind, code, text, source in rows), key=lambda x: -x[0])
    results = [{"kind": kind, "code": code, "text": text, "source": source} for score, kind, code, text, source in scored if score]
    return {"query": query, "results": results[:_LIMIT]}


def lookup_requirement(context: ChatContext, code: str) -> dict:
    row = _row(context, code)
    if row is None:
        return {"found": False, "code": code, "note": _NO_ANALYSIS if context.outputs is None else "그 번호의 요구사항이 없습니다."}
    tests = {t.code: t for t in context.tests}
    return {
        "found": True, "code": row.code, "text": row.text, "source": row.source, "verdict": row.verdict,
        "reasons": list(row.reasons), "missing_conditions": list(row.missing), "explanation": row.explanation,
        "risk": row.risk, "confirmed": row.confirmed, "confirmed_by": row.confirmed_by, "confirmed_at": _korean_time(row.confirmed_at),
        "reuse": row.reuse,
        "tests": [{"code": c, "text": tests[c].text if c in tests else None, "source": tests[c].source if c in tests else None}
                  for c in row.tests],
    }


def list_requirements(context: ChatContext, verdict: str | None = None) -> dict:
    if context.outputs is None:
        return {"requirements": [], "note": _NO_ANALYSIS}
    rows = [r for r in context.outputs.matrix if verdict in (None, "", r.verdict)]
    return {"counts": context.outputs.counts,
            "requirements": [{"code": r.code, "text": r.text[:120], "verdict": r.verdict, "reasons": list(r.reasons),
                              "confirmed": r.confirmed} for r in rows]}


def lookup_test_item(context: ChatContext, code: str) -> dict:
    test = next((t for t in context.tests if t.code.lower() == code.strip().lower()), None)
    if test is None:
        return {"found": False, "code": code}
    used_by = [r.code for r in (context.outputs.matrix if context.outputs else ()) if test.code in r.tests]
    return {"found": True, "code": test.code, "text": test.text, "source": test.source, "used_by_requirements": used_by}


def lookup_criteria(context: ChatContext, standard: str | None = None, keyword: str | None = None,
                    condition_key: str | None = None) -> dict:
    """판정 기준표에서 값을 그대로 꺼낸다(숫자는 검색하지 않는다). 출처 URL과 근거 수준을 함께 준다."""
    rows = [c for c in context.criteria
            if (not standard or standard.lower() in c.standard.lower())
            and (not keyword or all(t in c.clause.lower() for t in _terms(keyword)))
            and (not condition_key or condition_key == c.condition_key)]
    return {"criteria": [asdict(c) for c in rows[:20]], "note": None if rows else "기준표에 맞는 행이 없습니다."}


def search_history(context: ChatContext, query: str) -> dict:
    """검색어가 없으면 최근 확정한 것부터 보여 준다('지난번엔 어떻게 했지?'처럼 특정 요구를 말하지 않는 질문)."""
    terms = _terms(query)
    if not terms:
        recent = sorted(context.history, key=lambda h: h.confirmed_at, reverse=True)
        return {"history": [_history_json(h) for h in recent[:_LIMIT]]}
    hits = sorted(((_score(terms, h.requirement_text), h) for h in context.history), key=lambda x: -x[0])
    return {"history": [_history_json(h) for score, h in hits if score][:_LIMIT]}


def _history_json(row: HistoryRow) -> dict:
    return {**asdict(row), "confirmed_at": _korean_time(row.confirmed_at)}


def _korean_time(iso: str | None) -> str | None:
    """DB 시각(UTC) → 한국 시간. 자정 무렵 UTC 날짜가 하루 어긋나 답에 그대로 나오는 것을 막는다."""
    if not iso:
        return iso
    moment = datetime.fromisoformat(iso).astimezone(_KST)
    return f"{moment:%Y-%m-%d %H:%M} (한국 시간)"


def explain_reason(code: str) -> dict:
    meaning = REASON_MEANING.get(code.strip())
    return {"found": meaning is not None, "code": code, "meaning": meaning}


def _row(context: ChatContext, code: str) -> MatrixRow | None:
    if context.outputs is None:
        return None
    return next((r for r in context.outputs.matrix if r.code.lower() == code.strip().lower()), None)


def _normal(text: str) -> str:
    """소문자, 숫자 천 단위 쉼표 제거(1,000 = 1000)."""
    return re.sub(r"(?<=\d),(?=\d)", "", text.lower())


def _terms(text: str) -> list[str]:
    return [t for t in re.split(r"[\s/()\[\],:;?!·]+", _normal(text)) if len(t) >= 2]


def _score(terms: list[str], text: str) -> int:
    normal = _normal(text)
    return sum(1 for t in terms if t in normal)
