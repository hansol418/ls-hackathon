"""같은 정답에 대한 엔진 실행 여러 번을 한 표로 묶는다(시험용 세트 FROZEN.md 4절의 "5번을 묶는 법").

  python -m eval.runs --gold <정답 경로> --pred 실행1.json 실행2.json ... [--out runs.md]

실행마다 eval.report와 같은 score()로 채점하고, 지표마다 실행별 값·평균·최솟값~최댓값을 적는다.
값이 정의되지 않은 실행(분모 0)은 평균·범위에서 빼고 표에는 `-`로 적는다. 실행 결과를 고르거나 버리지 않는다.
"""

import argparse
import sys

from eval.io import load_engine, load_gold
from eval.scoring import metric_by_key, score

HEADLINE = (("detection_rate", "검출률"), ("escape_count", "유출(건)"), ("verdict_agreement", "판정 일치율"), ("kappa", "Cohen's kappa"))
SECONDARY = (
    ("false_call_rate", "과검률"), ("needs_review_rate", "확인 필요 비율"), ("match_hit_at_1", "짝 적중률@1"),
    ("hard_negative_rate", "착각 짝 비율"), ("partial_detection_rate", "부분 검증 탐지율"), ("reason_accuracy", "이유 정확도"),
    ("missing_condition_accuracy", "빠진 조건 정확도"), ("bulk_exclusion_accuracy", "일괄 제외 정확도"),
)
_PERCENT = {key for key, _ in HEADLINE + SECONDARY} - {"escape_count", "kappa"}


def run_values(result):
    """score() 결과 하나 → {지표 키: 값}. 값이 없으면 None."""
    values = {"escape_count": result["escape_count"], "kappa": result["kappa"]}
    for key, _ in HEADLINE + SECONDARY:
        if key not in values:
            values[key] = metric_by_key(result, key)["value"]
    return values


def summarize(results):
    """실행 여러 개의 결과 → {지표 키: {"runs": [...], "mean", "min", "max", "n"}}. None은 평균·범위에서 뺀다."""
    per_run = [run_values(result) for result in results]
    summary = {}
    for key, _ in HEADLINE + SECONDARY:
        runs = [values[key] for values in per_run]
        defined = [value for value in runs if value is not None]
        summary[key] = {
            "runs": runs,
            "n": len(defined),
            "mean": sum(defined) / len(defined) if defined else None,
            "min": min(defined) if defined else None,
            "max": max(defined) if defined else None,
        }
    return summary


def _fmt(key, value):
    if value is None:
        return "-"
    if key in _PERCENT:
        return f"{value * 100:.1f} %"
    if key == "escape_count":
        return f"{value:g}"
    return f"{value:.3f}"


def render(summary, pred_paths, gold_path):
    head = ["지표"] + [f"실행 {i}" for i in range(1, len(pred_paths) + 1)] + ["평균", "최솟값~최댓값"]
    lines = ["# 실행 묶음 채점", "", f"- 정답: `{gold_path}`", f"- 실행 {len(pred_paths)}번:"]
    lines += [f"  {i}. `{path}`" for i, path in enumerate(pred_paths, start=1)]
    for title, keys in (("대표 숫자", HEADLINE), ("함께 보는 숫자", SECONDARY)):
        lines += ["", f"## {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for key, name in keys:
            row = summary[key]
            spread = "-" if row["min"] is None else f"{_fmt(key, row['min'])} ~ {_fmt(key, row['max'])}"
            cells = [name] + [_fmt(key, value) for value in row["runs"]] + [_fmt(key, row["mean"]), spread]
            lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "- 실행마다의 구간(Wilson·검토 건 부트스트랩)과 기준값 표·한도 사례는 실행별 `eval.report` 보고서에 있다"]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="엔진 실행 여러 번을 한 표로 묶어 채점한다")
    parser.add_argument("--gold", required=True, help="정답셋 경로(.xlsx / 검토 건 폴더 / gold.json)")
    parser.add_argument("--pred", required=True, nargs="+", help="실행마다의 엔진 출력 JSON(검토 건 여럿을 묶은 목록도 된다)")
    parser.add_argument("--out", default=None, help="표를 저장할 .md 경로")
    args = parser.parse_args(argv)
    gold_labels = load_gold(args.gold)
    results = [score(gold_labels, load_engine(path)) for path in args.pred]
    text = render(summarize(results), args.pred, args.gold)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
    sys.stdout.reconfigure(errors="replace")
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
