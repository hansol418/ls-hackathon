"""나눠 읽기 규칙(엔진 속도 2차 Spec FR-101~104·106).

AI가 요구사항마다 조건을 써 내는 시간이 분석 시간의 대부분이라(2026-11-25 실측), 문서 조각을 묶음으로 나눠
동시에 부른다. 한 조항이 여러 문단·행으로 이어질 수 있어 같은 절 번호가 이어진 조각은 갈라 놓지 않는다.
"""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

from engine.usecases.ports import ProviderLog, TextChunk

In = TypeVar("In")
Out = TypeVar("Out")


def make_batches(chunks: Sequence[TextChunk], batch_size: int) -> list[list[TextChunk]]:
    """문서 순서를 지키며 조각을 묶음 크기(조각 수) 안으로 채운다. 한 조항이 묶음 크기보다 길면 그 조항만 한 묶음이 된다."""
    if batch_size < 1:
        raise ValueError(f"묶음 크기는 1 이상이어야 함: {batch_size}")
    batches: list[list[TextChunk]] = []
    current: list[TextChunk] = []
    for unit in _clause_units(chunks):
        if current and len(current) + len(unit) > batch_size:
            batches.append(current)
            current = []
        current = current + unit
    if current:
        batches.append(current)
    return batches


def _clause_units(chunks: Sequence[TextChunk]) -> list[list[TextChunk]]:
    """같은 절 번호의 조각은 문서 어디에 있든 한 덩어리(처음 나온 자리 순서). 절 번호가 없는 조각(머리말, 표 행)은 하나씩.

    요구 문서 끝의 검증 방법 대조표가 본문 조항과 같은 번호로 떨어져 나오는 양식이 있다(C-DEV-03). 통째로 읽을 때처럼
    AI가 둘을 한 요구사항으로 합치려면 같은 묶음에 있어야 한다."""
    units: list[list[TextChunk]] = []
    by_section: dict[str, list[TextChunk]] = {}
    for chunk in chunks:
        section = chunk.location.section
        if section is None:
            units.append([chunk])
        elif section in by_section:
            by_section[section].append(chunk)
        else:
            by_section[section] = [chunk]
            units.append(by_section[section])
    return units


def run_in_order(items: Sequence[In], work: Callable[[In], Out], max_parallel: int) -> list[Out]:
    """묶음을 동시에 돌리고 입력 순서대로 모은다. 하나라도 실패하면 그 오류를 그대로 올린다(일부만 돌려주지 않음)."""
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=min(max_parallel, len(items))) as pool:
        jobs = [pool.submit(work, item) for item in items]
        return [job.result() for job in jobs]


def run_stage(items: Sequence[In], work: Callable[[In], Out], providers: ProviderLog | None, max_parallel: int) -> list[Out]:
    """나눠 부른 한 단계. 도중에 제공사가 바뀌어 결과가 섞였으면 단계를 다시 돌린다(FR-113). 전환은 머무르므로
    두 번째에는 모두 바뀐 제공사로 나온다."""
    mark = providers.mark() if providers else 0
    results = run_in_order(items, work, max_parallel)
    if providers and providers.mixed_since(mark):
        results = run_in_order(items, work, max_parallel)
    return results
