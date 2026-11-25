"""나눠 읽기 규칙(엔진 속도 2차 Spec FR-101~104·106, SC-101·102). AI 없이 조각 나누기와 순서대로 모으기를 본다."""

import threading

import pytest

from engine.usecases.batching import make_batches, run_in_order
from engine.usecases.ports import SourceLocation, TextChunk


def chunk(n: int, section: str | None = None) -> TextChunk:
    return TextChunk(SourceLocation("DOC", section=section), f"text {n}")


def flat(batches) -> list[TextChunk]:
    return [c for batch in batches for c in batch]


def test_no_chunks_makes_no_batches():
    assert make_batches([], 4) == []


def test_one_chunk_is_one_batch():
    only = chunk(1)
    assert make_batches([only], 4) == [[only]]


def test_exactly_batch_size_stays_one_batch():
    chunks = [chunk(n) for n in range(4)]
    assert make_batches(chunks, 4) == [chunks]


def test_one_over_batch_size_makes_two_batches():
    chunks = [chunk(n) for n in range(5)]
    assert make_batches(chunks, 4) == [chunks[:4], chunks[4:]]


def test_every_chunk_lands_in_exactly_one_batch_in_document_order():
    chunks = [chunk(n, section=f"4.{n // 2}") for n in range(11)]
    batches = make_batches(chunks, 3)
    assert flat(batches) == chunks
    assert all(len(b) >= 1 for b in batches)


def test_same_clause_is_never_split_across_batches():
    chunks = [chunk(0, "4.1"), chunk(1, "4.1"), chunk(2, "4.2"), chunk(3, "4.2"), chunk(4, "4.2")]
    batches = make_batches(chunks, 3)
    assert batches == [chunks[:2], chunks[2:]]


def test_clause_longer_than_batch_size_stays_whole_in_its_own_batch():
    chunks = [chunk(0, "1"), *[chunk(n, "2") for n in range(1, 6)], chunk(6, "3")]
    batches = make_batches(chunks, 2)
    assert chunks[1:6] in batches
    assert flat(batches) == chunks


def test_chunks_without_clause_number_are_separate_units():
    chunks = [chunk(n) for n in range(3)]
    assert make_batches(chunks, 2) == [chunks[:2], chunks[2:]]


def test_same_clause_far_apart_goes_to_the_same_batch():
    """요구 문서 끝의 검증 방법 대조표(3.2.1 | Coil | Test)가 본문 조항과 떨어져 있다(C-DEV-03, 2026-11-25 실측).
    다른 묶음에 들어가면 AI가 값 없는 요구사항을 하나 더 뽑아 확인 필요(값 없음)가 쏟아졌다."""
    body = [chunk(0, "3.2.1"), chunk(1, "3.3.1"), chunk(2, "3.4.1")]
    table = [chunk(3), chunk(4, "3.2.1"), chunk(5, "3.3.1"), chunk(6, "3.4.1")]
    batches = make_batches(body + table, 2)
    for clause in ("3.2.1", "3.3.1", "3.4.1"):
        holding = [b for b in batches if any(c.location.section == clause for c in b)]
        assert len(holding) == 1
    assert sorted(id(c) for c in flat(batches)) == sorted(id(c) for c in body + table)


def test_clause_order_follows_first_appearance():
    chunks = [chunk(0, "4.1"), chunk(1, "4.2"), chunk(2, "4.1")]
    assert flat(make_batches(chunks, 1)) == [chunks[0], chunks[2], chunks[1]]


def test_batch_size_below_one_is_rejected():
    with pytest.raises(ValueError):
        make_batches([chunk(1)], 0)


def test_run_in_order_keeps_input_order_even_when_finishing_out_of_order():
    release_first = threading.Event()

    def work(n: int) -> int:
        if n == 0:
            release_first.wait(timeout=2)
        else:
            release_first.set()
        return n * 10

    assert run_in_order([0, 1, 2], work, max_parallel=3) == [0, 10, 20]


def test_run_in_order_with_nothing_returns_empty():
    assert run_in_order([], lambda n: n, max_parallel=4) == []


def test_one_failing_batch_fails_the_whole_run():
    def work(n: int) -> int:
        if n == 1:
            raise RuntimeError("batch 1 failed")
        return n

    with pytest.raises(RuntimeError, match="batch 1 failed"):
        run_in_order([0, 1, 2], work, max_parallel=3)


def test_run_in_order_never_exceeds_max_parallel():
    lock, running, peak = threading.Lock(), [0], [0]

    def work(n: int) -> int:
        with lock:
            running[0] += 1
            peak[0] = max(peak[0], running[0])
        threading.Event().wait(0.02)
        with lock:
            running[0] -= 1
        return n

    run_in_order(list(range(10)), work, max_parallel=3)
    assert peak[0] <= 3
