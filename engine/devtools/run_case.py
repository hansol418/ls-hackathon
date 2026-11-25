"""개발용 세트를 실제 AI로 분석해 엔진 결과 JSON을 만든다. 채점은 정현의 eval/(PR #10)이 이 JSON을 읽는다.

    .venv/Scripts/python -m engine.devtools.run_case --case tests/fixtures/dev/ev-relay --out <결과.json>
    python -m eval.report --gold <같은 검토 건 폴더> --pred <결과.json> --out report.md   (정현 채점)

기본은 case.json이 가리키는 문서 파일(Word·Excel·PDF)을 직접 읽는다. --from-text는 문서 파일이 없는 시험 데이터용으로
requirements.json·test_items.json의 원문 문장을 조각으로 넣는다. 정답(gold.json)은 읽지 않는다. AI 호출은 돈이 든다.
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
from engine.adapters.test_item_cache import FileTestItemCache
from engine.devtools.case_inputs import CaseInputMissing, file_inputs, text_inputs
from engine.usecases.analyze import AnalysisFailed, AnalysisResult, analyze, explain_verdicts
from engine.usecases.ports import EnginePorts, SourceLocation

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


class TimedAsker:
    """AI 호출마다 단계와 걸린 시간을 남긴다. 분석이 어디서 오래 걸리는지 재려는 것이다(Vercel 실행 시간 상한, Spec Q-6)."""

    def __init__(self, ask, clock=time.perf_counter) -> None:
        self.ask, self.clock, self.timings = ask, clock, []
        self.label = getattr(ask, "label", "timed")

    def __call__(self, prompt: tuple[str, str], schema: dict) -> dict:
        started = self.clock()
        try:
            return self.ask(prompt, schema)
        finally:
            self.timings.append({"stage": _stage_of(schema), "seconds": round(self.clock() - started, 1)})


def _stage_of(schema: dict) -> str:
    properties = schema.get("properties", {})
    if "test_items" in properties:
        return "extract_test_items"
    if "requirements" in properties:
        item = properties["requirements"].get("items", {}).get("properties", {})
        return "extract_requirements" if "chunk_index" in item else "match"
    return "explain"


def build_asker() -> FallbackAsker:
    claude = ClaudeAsker(anthropic.Anthropic(), ClaudeSettings.from_env())
    try:
        gemini = GeminiAsker(genai.Client(api_key=required_env("GEMINI_API_KEY", "...")), GeminiSettings.from_env())
    except SettingMissing:
        gemini = None
    return FallbackAsker(claude, gemini)


def run_case(
    case_dir: Path, asker: FallbackAsker, from_text: bool = False, cache_dir: Path | None = None
) -> tuple[AnalysisResult, dict]:
    """(분석 결과, 시간 기록). 판정이 나오기까지와 설명까지를 따로 잰다(화면은 판정을 먼저 보여 준다)."""
    case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    request, reader = (text_inputs if from_text else file_inputs)(case_dir, case)
    timed = asker if isinstance(asker, TimedAsker) else TimedAsker(asker)
    cache = FileTestItemCache(cache_dir) if cache_dir else None
    ports = EnginePorts(reader, AiExtractor(timed), AiMatcher(timed), AiExplainer(timed), cache, _cache_tag(asker))
    started = time.perf_counter()
    judged = analyze(request, ports, explain=False)
    to_verdicts = time.perf_counter() - started
    result = explain_verdicts(judged, ports)
    timing = {"seconds_to_verdicts": round(to_verdicts, 1), "seconds_total": round(time.perf_counter() - started, 1),
              "test_cache": "on" if cache else "off", "calls": timed.timings}
    return result, timing


def _cache_tag(asker) -> str:
    """저장된 성적서 결과를 쓸 수 있는 AI 설정(제공사·모델·지시문 버전). 하나라도 바뀌면 새로 읽는다."""
    labels = [getattr(a, "label", "") for a in (getattr(asker, "primary", asker), getattr(asker, "secondary", None)) if a]
    return f"{'+'.join(labels)}|{PROMPT_VERSION}"


def to_results_json(case_id: str, result: AnalysisResult, asker: FallbackAsker, timing: dict) -> dict:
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
        "timing": timing,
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
    parser.add_argument("--from-text", action="store_true", help="문서 파일 대신 requirements.json·test_items.json의 원문 문장을 조각으로(시험 데이터용)")
    parser.add_argument("--no-cache", action="store_true", help="저장된 성적서 결과를 쓰지 않고 새로 읽는다")
    args = parser.parse_args(argv)
    load_dotenv(ROOT / ".env")
    try:
        asker = build_asker()
        cache_dir = None if args.no_cache else ROOT / ".cache" / "engine" / "test_items"
        result, timing = run_case(args.case, asker, args.from_text, cache_dir)
    except (SettingMissing, AnalysisFailed, CaseInputMissing) as error:
        print(f"분석 실패: {error}", file=sys.stderr)
        return 1
    case_id = json.loads((args.case / "case.json").read_text(encoding="utf-8"))["case_id"]
    payload = to_results_json(case_id, result, asker, timing)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"완료: 요구 {len(result.requirements)}개, 시험 {len(result.test_items)}개, AI {payload['ai']['providers_used']}, "
          f"판정까지 {timing['seconds_to_verdicts']}초·설명까지 {timing['seconds_total']}초(성적서 저장소 {timing['test_cache']}) → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
