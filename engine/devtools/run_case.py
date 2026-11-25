"""개발용 세트를 실제 AI로 분석해 엔진 결과 JSON을 만든다. 채점은 정현의 eval/(PR #10)이 이 JSON을 읽는다.

    .venv/Scripts/python -m engine.devtools.run_case --case tests/fixtures/dev/ev-relay --out <결과.json>
    python -m eval.report --gold <같은 검토 건 폴더> --pred <결과.json> --out report.md   (정현 채점)

문서 읽기(단계 D) 전이라 requirements.json·test_items.json의 원문 문장을 조각으로 넣는다. 정답(gold.json)이나
요구 ID 대응 칸은 넣지 않는다. AI 호출은 돈이 든다.
"""

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

import anthropic
from google import genai

from engine.adapters.ai_fallback import FallbackAsker
from engine.adapters.ai_ports import AiExplainer, AiExtractor, AiMatcher
from engine.adapters.ai_prompts import PROMPT_VERSION
from engine.adapters.claude_call import ClaudeAsker, ClaudeSettings
from engine.adapters.contract_json import condition_to_json, verdict_to_json
from engine.adapters.env_settings import SettingMissing, required_env
from engine.adapters.gemini_call import GeminiAsker, GeminiSettings
from engine.usecases.analyze import AnalysisFailed, AnalysisRequest, AnalysisResult, analyze
from engine.usecases.ports import DocumentInput, EnginePorts, ReadResult, SourceLocation, TextChunk

ROOT = Path(__file__).resolve().parents[2]


def load_dotenv(path: Path) -> None:
    """.env를 환경변수로 올린다(이미 있는 값은 덮지 않는다). 값은 출력하지 않는다."""
    import os

    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


class PreparedReader:
    """문서 ID → 미리 만든 조각. 단계 D의 진짜 읽기 어댑터 대신 쓴다."""

    def __init__(self, chunks_by_document: dict[str, tuple[TextChunk, ...]]) -> None:
        self.chunks_by_document = chunks_by_document

    def read(self, document: DocumentInput) -> ReadResult:
        return ReadResult(self.chunks_by_document.get(document.document_id, ()))


def _chunks(rows: list[dict]) -> dict[str, tuple[TextChunk, ...]]:
    grouped: dict[str, list[TextChunk]] = {}
    for row in rows:
        location = SourceLocation(**row["source"])
        grouped.setdefault(location.document_id, []).append(TextChunk(location, row["text_original"]))
    return {doc: tuple(chunks) for doc, chunks in grouped.items()}


def build_asker() -> FallbackAsker:
    claude = ClaudeAsker(anthropic.Anthropic(), ClaudeSettings.from_env())
    try:
        gemini = GeminiAsker(genai.Client(api_key=required_env("GEMINI_API_KEY", "...")), GeminiSettings.from_env())
    except SettingMissing:
        gemini = None
    return FallbackAsker(claude, gemini)


def run_case(case_dir: Path, asker: FallbackAsker) -> AnalysisResult:
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    requirements = json.loads((case_dir / "requirements.json").read_text(encoding="utf-8"))
    test_items = json.loads((case_dir / "test_items.json").read_text(encoding="utf-8"))
    reader = PreparedReader({**_chunks(requirements), **_chunks(test_items)})
    request = AnalysisRequest(
        case_kind=case["case_type"],
        requirement_document=DocumentInput(case["requirement_docs"][0], "requirements", b""),
        test_documents=tuple(DocumentInput(doc, "tests", b"") for doc in case["test_docs"]),
    )
    ports = EnginePorts(reader, AiExtractor(asker), AiMatcher(asker), AiExplainer(asker))
    return analyze(request, ports)


def to_results_json(case_id: str, result: AnalysisResult, asker: FallbackAsker, seconds: float) -> dict:
    verdicts = []
    for record in result.verdicts:
        row = verdict_to_json(record.verdict, record.bulk_exclude_reasons)
        row["candidates"] = [{"test_item_id": m.test_item_id, "confidence": m.confidence} for m in record.candidates]
        row["explanation"] = asdict(record.explanation) if record.explanation else None
        row["explanation_note"] = record.explanation_note
        verdicts.append(row)
    return {
        "case_id": case_id,
        "case_kind": result.case_kind,
        "ai": {"providers_used": list(asker.providers_used()), "switch_reason": asker.switch_reason, "prompt_version": PROMPT_VERSION},
        "elapsed_seconds": round(seconds, 1),
        "requirements": [
            {"requirement_id": r.requirement.requirement_id, "origin": r.requirement.origin, "source": _source(r.source),
             "text_original": r.requirement.text_original, "category": r.category, "language": r.language,
             "conditions": [condition_to_json(c) for c in r.requirement.conditions]}
            for r in result.requirements
        ],
        "test_items": [
            {"test_item_id": t.test_item.test_item_id, "source": _source(t.source), "result": t.test_item.result,
             "text_original": t.test_item.text_original, "conditions": [condition_to_json(c) for c in t.test_item.conditions]}
            for t in result.test_items
        ],
        "verdicts": verdicts,
        "document_errors": [asdict(e) for e in result.document_errors],
    }


def _source(location: SourceLocation) -> dict:
    return {k: v for k, v in asdict(location).items() if v is not None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="개발용 세트를 실제 AI로 분석해 엔진 결과 JSON을 만든다")
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    load_dotenv(ROOT / ".env")
    try:
        asker = build_asker()
        started = time.perf_counter()
        result = run_case(args.case, asker)
    except (SettingMissing, AnalysisFailed) as error:
        print(f"분석 실패: {error}", file=sys.stderr)
        return 1
    case_id = json.loads((args.case / "case.json").read_text(encoding="utf-8"))["case_id"]
    payload = to_results_json(case_id, result, asker, time.perf_counter() - started)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"완료: 요구 {len(result.requirements)}개, 시험 {len(result.test_items)}개, AI {payload['ai']['providers_used']}, {payload['elapsed_seconds']}초 → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
