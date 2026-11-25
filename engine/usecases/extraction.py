"""문서 읽기와 조건 뽑기. 요구서와 성적서를 동시에 읽고, 성적서는 한 번 읽은 결과를 저장해 다시 쓴다.

속도 결정(2026-11-25 한솔): 분석 시간의 가장 큰 몫이 성적서 읽기(약 60초)였다. 성적서는 잘 바뀌지 않고 (나) 재사용
검토 건에서는 같은 기반 제품 성적서를 여러 번 대조하므로, 파일 내용·AI 설정이 같으면 저장된 결과를 쓴다.
"""

import hashlib
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from engine.domain.models import Requirement, TestItem
from engine.usecases.batching import make_batches, run_stage
from engine.usecases.ports import DocumentInput, EnginePorts, ExtractedTestItem, TextChunk
from engine.usecases.records import AnalysisRequest, DocumentError, RequirementRecord, TestItemRecord, call_ai

_Read = tuple[list[TextChunk], DocumentError | None]

# 묶음 하나에 넣는 문서 조각 수와 동시에 부르는 AI 호출 수(엔진 속도 2차 FR-101, NFR-101).
# 3은 2026-11-25 로컬 실측(2·3·4·6·8 비교)에서 정답을 지키며 가장 빨랐다. 2는 C-DEV-02에서 1건 틀렸다.
READ_BATCH_SIZE = 3
MAX_PARALLEL_AI = 8


def extract_all(
    request: AnalysisRequest, ports: EnginePorts
) -> tuple[tuple[RequirementRecord, ...], tuple[TestItemRecord, ...], tuple[DocumentError, ...]]:
    """요구 문서와 시험 문서를 동시에 읽는다. 따로 읽기 두 개를 합친 것과 같다(엔진 속도 2차 SC-107)."""
    with ThreadPoolExecutor(max_workers=2) as pool:
        requirement_job = pool.submit(extract_requirements_only, request.requirement_document, ports)
        test_job = pool.submit(extract_tests_only, request.test_documents, ports)
        requirement_records, requirement_errors = requirement_job.result()
        test_records, test_errors = test_job.result()
    return requirement_records, test_records, requirement_errors + test_errors


def extract_requirements_only(
    document: DocumentInput, ports: EnginePorts
) -> tuple[tuple[RequirementRecord, ...], tuple[DocumentError, ...]]:
    """요구 문서만 읽는다. 화면이 시험 문서를 기다리지 않고 요구사항 목록을 먼저 띄울 수 있게 한다(FR-110)."""
    records, error = _requirements_of(ports, document)
    return records, (error,) if error else ()


def extract_tests_only(
    documents: Sequence[DocumentInput], ports: EnginePorts
) -> tuple[tuple[TestItemRecord, ...], tuple[DocumentError, ...]]:
    """시험 문서(들)만 읽는다(FR-111). 시험 항목 번호는 문서의 시험 번호를 그대로 쓴다."""
    if not documents:
        return (), ()
    with ThreadPoolExecutor(max_workers=len(documents)) as pool:
        results = [job.result() for job in [pool.submit(_test_items_of, ports, d) for d in documents]]
    extracted = [item for items, _ in results for item in items]
    records = tuple(
        TestItemRecord(TestItem(test_id, item.conditions, item.result, item.text_original), item.source)
        for test_id, item in zip(assign_test_item_ids(extracted), extracted)
    )
    return records, tuple(error for _, error in results if error)


def _read(ports: EnginePorts, document: DocumentInput) -> _Read:
    result = ports.reader.read(document)
    if result.error_code:
        return [], DocumentError(document.document_id, document.filename, result.error_code, result.cause, result.hint)
    return list(result.chunks), None


def _requirements_of(ports: EnginePorts, document: DocumentInput) -> tuple[tuple[RequirementRecord, ...], DocumentError | None]:
    chunks, error = _read(ports, document)
    if not chunks:
        return (), error
    extracted = _extract_in_batches(ports, chunks, ports.extractor.extract_requirements)
    records = tuple(
        RequirementRecord(Requirement(f"R-{n:03d}", item.conditions, "ai", item.text_original), item.source, item.category, item.language)
        for n, item in enumerate(extracted, start=1)
    )
    return records, error


def _test_items_of(ports: EnginePorts, document: DocumentInput) -> tuple[list[ExtractedTestItem], DocumentError | None]:
    key = f"{hashlib.sha256(document.content).hexdigest()}|{ports.cache_tag}"
    cached = ports.test_cache.get(key) if ports.test_cache else None
    if cached is not None:
        return [_restamp(item, document) for item in cached], None
    chunks, error = _read(ports, document)
    if not chunks:
        return [], error
    extracted = _extract_in_batches(ports, chunks, ports.extractor.extract_test_items)
    if ports.test_cache:
        ports.test_cache.put(key, extracted)
    return list(extracted), error


def _extract_in_batches(ports: EnginePorts, chunks: Sequence[TextChunk], extract) -> list:
    """조각을 묶음으로 나눠 동시에 뽑고 문서 순서대로 합친다. 묶음 하나라도 실패하면 읽기 전체가 실패한다(FR-106)."""
    batches = make_batches(chunks, READ_BATCH_SIZE)
    per_batch = call_ai("extract", lambda: run_stage(batches, extract, ports.providers, MAX_PARALLEL_AI))
    return [item for items in per_batch for item in items]


def _restamp(item: ExtractedTestItem, document: DocumentInput) -> ExtractedTestItem:
    """같은 내용의 파일이 다른 문서 번호·판으로 올라와도 이번 문서의 번호로 위치를 적는다."""
    return replace(item, source=replace(item.source, document_id=document.document_id, version=document.version))


def assign_test_item_ids(extracted: Sequence[ExtractedTestItem]) -> list[str]:
    """문서의 시험 번호를 그대로 쓴다(정답·화면과 같은 번호). 번호가 없거나 겹치면 엔진 번호 T-nnn을 붙인다."""
    labels = [item.label.strip() for item in extracted]
    taken = {label for label in labels if label}
    used: set[str] = set()
    ids = []
    for n, label in enumerate(labels, start=1):
        test_id = label if label and label not in used else _fresh(f"T-{n:03d}", taken | used)
        used.add(test_id)
        ids.append(test_id)
    return ids


def _fresh(candidate: str, taken: set[str]) -> str:
    suffix, test_id = 2, candidate
    while test_id in taken:
        test_id, suffix = f"{candidate}#{suffix}", suffix + 1
    return test_id
