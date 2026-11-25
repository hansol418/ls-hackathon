"""문서 나눠 읽기와 제공사 섞임 방지(엔진 속도 2차 Spec FR-101·104~106·113, SC-102·109). AI·파일은 가짜."""

import threading

import pytest

from engine.domain.models import Condition
from engine.usecases.analyze import AnalysisFailed, AnalysisRequest
from engine.usecases.extraction import READ_BATCH_SIZE, extract_all
from engine.usecases.ports import (
    AiCallFailed,
    DocumentInput,
    EnginePorts,
    ExtractedRequirement,
    ExtractedTestItem,
    ReadResult,
    SourceLocation,
    TextChunk,
)

REQ_DOC = DocumentInput("REQ", "req.docx", b"req")
TEST_DOC = DocumentInput("DVPR", "dvpr.xlsx", b"dvpr")
CLAUSES = READ_BATCH_SIZE * 2 + 1  # 묶음이 세 개 이상 나오게


class ManyChunkReader:
    def read(self, document):
        if document.document_id == "REQ":
            chunks = [TextChunk(SourceLocation("REQ", section=f"4.{n}"), f"req {n}") for n in range(CLAUSES)]
        else:
            chunks = [TextChunk(SourceLocation("DVPR", sheet="DVP&R", row=n), f"T-{n:02d} test") for n in range(CLAUSES)]
        return ReadResult(tuple(chunks))


class BatchRecordingExtractor:
    """묶음마다 받은 조각을 기록하고, 조각 하나당 요구사항·시험 항목 하나를 돌려준다."""

    def __init__(self, fail_on_text: str | None = None) -> None:
        self.requirement_calls: list[list[str]] = []
        self.test_calls: list[list[str]] = []
        self.fail_on_text = fail_on_text
        self.lock = threading.Lock()

    def extract_requirements(self, chunks):
        with self.lock:
            self.requirement_calls.append([c.text for c in chunks])
        if any(c.text == self.fail_on_text for c in chunks):
            raise AiCallFailed("묶음 응답 형식 오류")
        return [ExtractedRequirement(c.location, c.text, (Condition("cycles", min=1),), "durability_env", "en") for c in chunks]

    def extract_test_items(self, chunks):
        with self.lock:
            self.test_calls.append([c.text for c in chunks])
        return [ExtractedTestItem(c.location, c.text, (Condition("cycles", min=1),), "pass", c.text.split()[0]) for c in chunks]


class ScriptedProviders:
    """ProviderLog 가짜: 정해 둔 횟수만큼 '섞였음'을 알린다."""

    def __init__(self, mixed_times: int = 0) -> None:
        self.mixed_times, self.marks = mixed_times, 0

    def mark(self) -> int:
        self.marks += 1
        return 0

    def mixed_since(self, mark: int) -> bool:
        if self.mixed_times:
            self.mixed_times -= 1
            return True
        return False


def ports(extractor, providers=None) -> EnginePorts:
    return EnginePorts(ManyChunkReader(), extractor, None, None, providers=providers)


def request(with_tests: bool = True) -> AnalysisRequest:
    return AnalysisRequest("same_project", REQ_DOC, (TEST_DOC,) if with_tests else ())


def test_requirement_document_is_read_in_several_batches_each_within_size():
    extractor = BatchRecordingExtractor()
    extract_all(request(with_tests=False), ports(extractor))
    assert len(extractor.requirement_calls) >= 3
    assert all(len(call) <= READ_BATCH_SIZE for call in extractor.requirement_calls)
    assert sorted(t for call in extractor.requirement_calls for t in call) == sorted(f"req {n}" for n in range(CLAUSES))


def test_merged_requirements_keep_document_order_and_numbering():
    requirements, _, _ = extract_all(request(with_tests=False), ports(BatchRecordingExtractor()))
    assert [r.requirement.text_original for r in requirements] == [f"req {n}" for n in range(CLAUSES)]
    assert [r.requirement.requirement_id for r in requirements] == [f"R-{n:03d}" for n in range(1, CLAUSES + 1)]


def test_test_document_is_also_read_in_batches_and_keeps_order():
    extractor = BatchRecordingExtractor()
    _, test_items, _ = extract_all(request(), ports(extractor))
    assert len(extractor.test_calls) >= 3
    assert [t.test_item.test_item_id for t in test_items] == [f"T-{n:02d}" for n in range(CLAUSES)]


def test_one_failing_batch_fails_the_whole_extraction():
    extractor = BatchRecordingExtractor(fail_on_text=f"req {READ_BATCH_SIZE + 1}")
    with pytest.raises(AnalysisFailed) as raised:
        extract_all(request(with_tests=False), ports(extractor))
    assert raised.value.stage == "extract"


def test_stage_is_rerun_when_providers_got_mixed():
    extractor = BatchRecordingExtractor()
    providers = ScriptedProviders(mixed_times=1)
    requirements, _, _ = extract_all(request(with_tests=False), ports(extractor, providers))
    batches = len(extractor.requirement_calls) // 2
    assert len(extractor.requirement_calls) == batches * 2
    assert len(requirements) == CLAUSES


def test_stage_is_not_rerun_when_one_provider_was_used():
    extractor = BatchRecordingExtractor()
    extract_all(request(with_tests=False), ports(extractor, ScriptedProviders(mixed_times=0)))
    first = len(extractor.requirement_calls)
    extractor2 = BatchRecordingExtractor()
    extract_all(request(with_tests=False), ports(extractor2))
    assert first == len(extractor2.requirement_calls)
