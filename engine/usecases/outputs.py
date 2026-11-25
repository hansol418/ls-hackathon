"""결과물(Compliance Matrix, DR 요약, 보완 시험 계획 초안)의 업무 규칙(Spec-outputs FR-301~305·307).

세 결과물 모두 "현재 판정"을 쓴다: 확정 값이 있으면 확정 값, 없으면(또는 다시 연 뒤 새 확정 전이면) 가장 최근
성공 실행의 AI 판정(판정결과-모양 7절). AI를 부르지 않고 저장된 값만 쓴다. 시각은 DB 값(ISO, UTC)을 그대로 비교한다.
"""

from collections import Counter
from dataclasses import dataclass

GAP_VERDICTS = ("partial", "missing")
VERDICT_ORDER = ("satisfied", "partial", "missing", "needs_review")
NOT_JUDGED = "not_judged"
UNRECORDED = "unrecorded"


@dataclass(frozen=True)
class RequirementRow:
    row_id: str
    code: str
    text: str
    category: str | None
    source: dict
    excluded: bool
    superseded: bool


@dataclass(frozen=True)
class TestRow:
    __test__ = False
    row_id: str
    code: str
    text: str
    source: dict


@dataclass(frozen=True)
class VerdictRow:
    requirement_row: str
    verdict: str
    reasons: tuple[str, ...]
    missing: tuple[dict, ...]
    explanation: str | None
    risk: str | None
    supplementary: tuple[dict, ...]
    used_tests: tuple[str, ...]


@dataclass(frozen=True)
class MatchRow:
    requirement_row: str
    test_row: str
    confidence: float


@dataclass(frozen=True)
class ConfirmationRow:
    requirement_row: str
    kind: str  # verdict_confirmed / reuse_recorded / reopened
    verdict: str | None
    reasons: tuple[str, ...]
    missing: tuple[dict, ...]
    reuse: str | None
    by: str
    at: str


@dataclass(frozen=True)
class CaseSnapshot:
    case_id: str
    title: str
    kind: str
    run_started_at: str
    requirements: tuple[RequirementRow, ...]
    tests: tuple[TestRow, ...]
    verdicts: tuple[VerdictRow, ...]
    matches: tuple[MatchRow, ...]
    confirmations: tuple[ConfirmationRow, ...]


@dataclass(frozen=True)
class MatrixRow:
    code: str
    text: str
    category: str | None
    source: dict
    tests: tuple[str, ...]
    verdict: str
    reasons: tuple[str, ...]
    missing: tuple[dict, ...]
    explanation: str | None
    risk: str | None
    supplementary: tuple[dict, ...]
    confirmed: bool
    confirmed_by: str | None
    confirmed_at: str | None
    reuse: str | None  # (가)는 None, (나)는 accepted / rejected / negotiating / unrecorded


@dataclass(frozen=True)
class PlanRow:
    draft_id: str
    requirement_code: str
    requirement_text: str
    source: dict
    conditions: tuple[dict, ...]
    status: str


@dataclass(frozen=True)
class CaseOutputs:
    case_id: str
    title: str
    kind: str
    matrix: tuple[MatrixRow, ...]
    dr_items: tuple[MatrixRow, ...]
    counts: dict[str, int]
    plan: tuple[PlanRow, ...]
    unrecorded_reuse: int


def build_outputs(snapshot: CaseSnapshot) -> CaseOutputs:
    live = sorted((r for r in snapshot.requirements if not r.excluded and not r.superseded), key=lambda r: r.code)
    matrix = tuple(_matrix_row(snapshot, requirement) for requirement in live)
    gaps = tuple(row for row in matrix if row.verdict in GAP_VERDICTS)
    tally = Counter(row.verdict for row in matrix)
    return CaseOutputs(
        snapshot.case_id, snapshot.title, snapshot.kind, matrix, gaps,
        {verdict: tally.get(verdict, 0) for verdict in VERDICT_ORDER},
        tuple(_plan_row(n, row) for n, row in enumerate(gaps, start=1)),
        sum(1 for row in matrix if row.reuse == UNRECORDED),
    )


def _matrix_row(snapshot: CaseSnapshot, requirement: RequirementRow) -> MatrixRow:
    ai = next((v for v in snapshot.verdicts if v.requirement_row == requirement.row_id), None)
    history = sorted((c for c in snapshot.confirmations if c.requirement_row == requirement.row_id), key=lambda c: c.at)
    decision = _current_decision(history)
    verdict, reasons, missing = (
        (decision.verdict, decision.reasons, decision.missing) if decision
        else (ai.verdict, ai.reasons, ai.missing) if ai else (NOT_JUDGED, (), ())
    )
    return MatrixRow(
        requirement.code, requirement.text, requirement.category, requirement.source,
        _tests_of(snapshot, requirement, ai), verdict, reasons, missing,
        ai.explanation if ai else None, ai.risk if ai else None, ai.supplementary if ai else (),
        decision is not None, decision.by if decision else None, decision.at if decision else None,
        _reuse(snapshot, history),
    )


def _current_decision(history: list[ConfirmationRow]) -> ConfirmationRow | None:
    """판정 확정·다시 열기 중 마지막이 판정 확정이면 그 기록(ERD 6절)."""
    decisive = [c for c in history if c.kind in ("verdict_confirmed", "reopened")]
    return decisive[-1] if decisive and decisive[-1].kind == "verdict_confirmed" else None


def _reuse(snapshot: CaseSnapshot, history: list[ConfirmationRow]) -> str | None:
    """(나)만. 가장 최근 실행 이후의 마지막 재사용 인정, 없으면 미입력(다시 분석하면 미입력으로, ERD 4절)."""
    if snapshot.kind != "carry_over":
        return None
    recorded = [c for c in history if c.kind == "reuse_recorded" and c.at > snapshot.run_started_at]
    return recorded[-1].reuse if recorded else UNRECORDED


def _tests_of(snapshot: CaseSnapshot, requirement: RequirementRow, ai: VerdictRow | None) -> tuple[str, ...]:
    codes = {t.row_id: t.code for t in snapshot.tests}
    matched = {codes[m.test_row] for m in snapshot.matches if m.requirement_row == requirement.row_id and m.test_row in codes}
    return tuple(sorted(matched | set(ai.used_tests if ai else ())))


def _plan_row(number: int, row: MatrixRow) -> PlanRow:
    """조건은 빠진 조건 먼저, 그다음 같은 키가 없는 보완 시험 후보만. 지어내지 않는다(IA REV-02d)."""
    keys = {c["key"] for c in row.missing}
    extra = tuple(c for c in row.supplementary if c.get("key") not in keys)
    return PlanRow(f"ST-{number:03d}", row.code, row.text, row.source, tuple(row.missing) + extra, "초안")
