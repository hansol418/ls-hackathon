"""개발용 실행 명령(engine.devtools.run_case)이 정현 채점(eval/, PR #10)이 읽는 모양으로 결과를 내는지 가짜 AI로 확인한다.

정현 채점은 결과의 requirements·verdicts 목록을 requirement_id로 합치고, 원문 위치(source)로 정답과 잇는다.
"""

import json
import re
from pathlib import Path

from engine.adapters.ai_fallback import FallbackAsker
from engine.devtools.run_case import run_case, to_results_json

EV_DIR = Path(__file__).parent / "fixtures" / "dev" / "ev-relay"


def _read(name):
    return json.loads((EV_DIR / name).read_text(encoding="utf-8"))


class FixtureAsker:
    """단계(조건 뽑기·짝짓기·설명)를 응답 스키마로 알아보고, 시험 데이터의 조건을 그대로 돌려준다."""

    label = "fake:fixture"

    def __call__(self, prompt, schema):
        properties = schema["properties"]
        if "requirements" in properties and "chunk_index" in properties["requirements"]["items"]["properties"]:
            return {"requirements": self._rows_for(prompt[1], _read("requirements.json"),
                                                   lambda r: {"category": r["category"], "language": "en"})}
        if "test_items" in properties:
            return {"test_items": self._rows_for(prompt[1], _read("test_items.json"), lambda t: {"result": t["result"]})}
        if "requirements" in properties:
            return {"requirements": [{"requirement_id": f"R-{n:03d}", "candidates": []} for n in range(1, 12)]}
        return {"text": "", "risk": "", "supplementary_test": []}

    @classmethod
    def _rows_for(cls, user_prompt, rows, extra):
        """나눠 읽기(엔진 속도 2차)로 묶음마다 받은 조각에만 답한다. 조각 원문이 시험 데이터 문장과 같다."""
        by_text = {row["text_original"]: row for row in rows}
        blocks = re.findall(r"\[chunk_index (\d+)\]\n(.*?)(?=\n\n\[chunk_index |\Z)", user_prompt, re.S)
        return [cls._row(int(i), by_text[text], extra(by_text[text])) for i, text in blocks if text in by_text]

    @staticmethod
    def _row(index, raw, extra):
        conditions = [{"key": c["key"], "min": c.get("min"), "max": c.get("max"), "unit": c.get("unit"),
                       "items": c.get("items", []), "value": c.get("value")} for c in raw["conditions"]]
        return {"chunk_index": index, "text_original": raw["text_original"], "conditions": conditions, **extra}


def test_results_have_case_id_sources_and_one_verdict_per_requirement():
    asker = FallbackAsker(FixtureAsker(), None)
    result, timing = run_case(EV_DIR, asker, from_text=True)
    payload = to_results_json("C-DEV-EVR-01", result, asker, timing)
    assert {t["stage"] for t in payload["timing"]["calls"]} == {"extract_requirements", "extract_test_items", "match", "explain"}
    assert payload["timing"]["seconds_to_verdicts"] <= payload["timing"]["seconds_total"]
    assert payload["case_id"] == "C-DEV-EVR-01"
    assert [r["source"] for r in payload["requirements"]] == [r["source"] for r in _read("requirements.json")]
    assert len(payload["verdicts"]) == 11
    assert {v["requirement_id"] for v in payload["verdicts"]} == {r["requirement_id"] for r in payload["requirements"]}
    assert payload["ai"]["providers_used"] == ["fake:fixture"]
    assert payload["ai"]["prompt_version"]


def test_results_never_read_answers():
    """실행 명령은 gold.json을 열지 않는다(정답이 엔진에 새어 들어가면 점수가 의미 없어진다)."""
    for name in ("run_case.py", "case_inputs.py"):
        source = (Path(__file__).parents[1] / "engine" / "devtools" / name).read_text(encoding="utf-8")
        assert '"gold.json"' not in source and "'gold.json'" not in source


def test_ai_calls_are_timed_by_stage():
    from engine.devtools.run_case import TimedAsker

    clock = iter([0.0, 2.5, 10.0, 11.0])
    asker = TimedAsker(lambda prompt, schema: {"ok": True}, clock=lambda: next(clock))
    asker(("s", "u"), {"properties": {"requirements": {"items": {"properties": {"chunk_index": {}}}}}})
    asker(("s", "u"), {"properties": {"text": {}}})
    assert asker.timings == [{"stage": "extract_requirements", "seconds": 2.5}, {"stage": "explain", "seconds": 1.0}]


def test_second_run_reuses_saved_test_items(tmp_path):
    first_asker, second_asker = FallbackAsker(FixtureAsker(), None), FallbackAsker(FixtureAsker(), None)
    run_case(EV_DIR, first_asker, from_text=True, cache_dir=tmp_path)
    _, timing = run_case(EV_DIR, second_asker, from_text=True, cache_dir=tmp_path)
    assert "extract_test_items" not in {t["stage"] for t in timing["calls"]}
