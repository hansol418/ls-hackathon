"""채점 명령. 사용법:

    .venv/Scripts/python -m eval.score --case tests/fixtures/dev/ev-relay --results <엔진결과.json>
    .venv/Scripts/python -m eval.score --case tests/fixtures/dev/ev-relay --rules-baseline
"""

import argparse
import json
import sys
from pathlib import Path

from eval.metrics import Mean, Ratio, score_case
from eval.rules_baseline import build_results

LABELS = [
    ("requirement_extraction", "① 요구 추출"),
    ("condition_accuracy", "① 조건 정확도"),
    ("match_at_1", "② 짝 @1"),
    ("match_at_3", "② 짝 @3"),
    ("detection_rate", "③ 검출률"),
    ("overcheck_rate", "③ 과검률"),
    ("miss_rate", "③ 미검률"),
    ("leak", "③ 유출"),
    ("needs_review_rate", "③ 확인 필요 비율"),
    ("verdict_agreement", "③ 판정 일치율"),
    ("partial_detection", "③ 부분 검증 탐지율"),
    ("reason_accuracy", "③ 이유 정확도(Jaccard 평균)"),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="정답셋과 엔진 결과를 비교해 층별 점수를 낸다")
    parser.add_argument("--case", required=True, type=Path, help="case.json·requirements.json·gold.json이 있는 폴더")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--results", type=Path, help="엔진 결과 JSON")
    source.add_argument("--rules-baseline", action="store_true", help="정답 조건·짝으로 규칙만 채점(개발용 세트만)")
    args = parser.parse_args(argv)
    try:
        results = build_results(args.case) if args.rules_baseline else _read(args.results)
        gold_tests = _read(args.case / "test_items.json") if (args.case / "test_items.json").exists() else []
        scores = score_case(_read(args.case / "requirements.json"), _read(args.case / "gold.json")["labels"], results, gold_tests)
    except (OSError, KeyError, ValueError) as error:
        print(f"채점 실패: {error}\n힌트: --case 폴더에 case.json·requirements.json·gold.json이 있는지, 결과 JSON 모양이 판정결과-모양.md와 같은지 확인하세요.", file=sys.stderr)
        return 1
    print(_table(scores))
    return 0


def _table(scores: dict) -> str:
    lines = ["| 지표 | 값 | 분자/분모 | 95% 구간 |", "|---|---|---|---|"]
    for key, label in LABELS:
        lines.append(_line(label, scores[key]))
    lines.append(f"| ① 정답에 없는 요구를 뽑은 수 | {scores['extra_requirements']} | — | — |")
    return "\n".join(lines)


def _line(label: str, score: Ratio | Mean) -> str:
    if isinstance(score, Mean):
        return f"| {label} | {_percent(score.value)} | n={score.count} | — |"
    interval = "—" if score.low is None else f"{_percent(score.low)}~{_percent(score.high)}"
    return f"| {label} | {_percent(score.value)} | {score.numerator}/{score.denominator} | {interval} |"


def _percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    raise SystemExit(main())
