"""나눠 읽기 규칙(엔진 속도 2차 Spec FR-101~104·106).

AI가 요구사항마다 조건을 써 내는 시간이 분석 시간의 대부분이라(2026-11-25 실측), 문서 조각을 묶음으로 나눠
동시에 부른다. 한 조항이 여러 문단·행으로 이어질 수 있어 같은 절 번호가 이어진 조각은 갈라 놓지 않는다.
"""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

from engine.usecases.ports import TextChunk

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
    """이어진 조각의 절 번호가 같으면 한 덩어리. 절 번호가 없는 조각(머리말, 표 행)은 하나씩."""
    units: list[list[TextChunk]] = []
    for chunk in chunks:
        section = chunk.location.section
        if units and section is not None and units[-1][-1].location.section == section:
            units[-1].append(chunk)
        else:
            units.append([chunk])
    return units


def run_in_order(items: Sequence[In], work: Callable[[In], Out], max_parallel: int) -> list[Out]:
    """묶음을 동시에 돌리고 입력 순서대로 모은다. 하나라도 실패하면 그 오류를 그대로 올린다(일부만 돌려주지 않음)."""
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=min(max_parallel, len(items))) as pool:
        jobs = [pool.submit(work, item) for item in items]
        return [job.result() for job in jobs]
