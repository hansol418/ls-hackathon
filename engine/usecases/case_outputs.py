"""검토 건 결과물 받기(Spec-outputs FR-308·309): 주인 확인 → 스냅숏 → 결과물. AI를 부르지 않는다."""

from dataclasses import dataclass
from typing import Protocol

from engine.usecases.case_ports import CaseAccess
from engine.usecases.outputs import CaseOutputs, CaseSnapshot, build_outputs


class NoAnalysisYet(Exception):
    """성공한 분석 실행이 없어 결과물을 만들 판정이 없다."""


class OutputSource(Protocol):
    def snapshot(self, case_id: str) -> CaseSnapshot: ...


@dataclass(frozen=True)
class OutputDeps:
    access: CaseAccess
    source: OutputSource


def case_outputs(case_id: str, token: str | None, deps: OutputDeps) -> CaseOutputs:
    case = deps.access.case_for(case_id, deps.access.user_of(token))
    return build_outputs(deps.source.snapshot(case.case_id))
