"""채점 보고서 CLI.

  python -m eval.report --gold <정답 경로> --pred <엔진 출력 JSON> [--out report.md]

정답 경로는 샘플 엑셀(.xlsx), 검토 건 폴더, gold.json 중 하나다(eval/io.py 참고).
"""

import argparse
import sys
from collections import Counter

from eval import codes
from eval.io import load_engine, load_gold
from eval.scoring import score

STAGE_OF = {
    "extraction_rate": "① 조건 뽑기",
    "match_hit_at_1": "② 짝짓기", "match_hit_at_3": "② 짝짓기",
    "match_precision": "② 짝짓기", "hard_negative_rate": "② 짝짓기",
    "bulk_exclusion_accuracy": "일괄 확정",
}


def _percent(value):
    return "-" if value is None else f"{value * 100:.1f} %"


def _interval(bounds):
    return "-" if bounds is None else f"{bounds[0] * 100:.1f} ~ {bounds[1] * 100:.1f} %"


def _count(metric):
    if metric["kind"] == "mean":
        return f"{metric['denominator']}건 평균"
    numerator = metric["numerator"]
    numerator_text = f"{numerator:g}" if isinstance(numerator, float) else str(numerator)
    return f"{numerator_text} / {metric['denominator']}"


def metric_table(metrics):
    lines = [
        "| 단계 | 지표 | 키 | 값 | n (분자 / 분모) | Wilson 95 % CI | 검토 건 부트스트랩 95 % CI |",
        "|---|---|---|---|---|---|---|",
    ]
    for metric in metrics:
        stage = STAGE_OF.get(metric["key"], "③ 판정")
        lines.append(
            f"| {stage} | {metric['name']} | `{metric['key']}` | {_percent(metric['value'])} | {_count(metric)} "
            f"| {_interval(metric['wilson_ci'])} | {_interval(metric['bootstrap_ci'])} |"
        )
    return lines


def confusion_table(matrix):
    header = "| 정답 \\ 엔진 | " + " | ".join(codes.VERDICT_KO[v] for v in codes.VERDICTS) + " | 합계 |"
    lines = [header, "|---" * (len(codes.VERDICTS) + 2) + "|"]
    for gold in codes.VERDICTS:
        row = [matrix[gold][pred] for pred in codes.VERDICTS]
        cells = " | ".join(str(count) for count in row)
        lines.append(f"| **{codes.VERDICT_KO[gold]}** | {cells} | {sum(row)} |")
    return lines


def _requirement_list(title, entries):
    if not entries:
        return [f"- {title}: 없음"]
    return [f"- {title}: " + ", ".join(entries)]


def summary_lines(result, gold_labels):
    joined = result["joined"]
    gold_manual, engine_manual = joined["manual_excluded"]
    status_counts = Counter(label.get("label_status") or "미기재" for label in gold_labels)
    verdict_counts = Counter(codes.VERDICT_KO[label["verdict"]] for label in gold_labels)
    return [
        f"- 정답 요구 {len(gold_labels)}개 (연구원 추가 `origin: manual` {gold_manual}개는 AI 점수에서 뺌)",
        "- 정답 판정 분포: " + ", ".join(f"{name} {count}" for name, count in sorted(verdict_counts.items())),
        "- 라벨 상태: " + ", ".join(f"{name} {count}" for name, count in sorted(status_counts.items())),
        f"- 원문 위치로 짝지어진 요구 {len(joined['pairs'])}개, 엔진이 뽑지 못한 요구 {len(joined['not_extracted'])}개",
        f"- 엔진이 잘못 뽑은 요구(정답에 없는 위치) {len(joined['spurious'])}개, 원문 위치가 없는 엔진 요구 "
        f"{len(joined['unlocated'])}개, 엔진 쪽 연구원 추가 요구 {engine_manual}개는 뺌",
    ]


def headline_lines(result):
    by_key = {metric["key"]: metric for metric in result["metrics"]}
    return [
        f"- **검출률** {_percent(by_key['detection_rate']['value'])} ({_count(by_key['detection_rate'])})",
        f"- **과검률** {_percent(by_key['false_call_rate']['value'])} ({_count(by_key['false_call_rate'])})",
        f"- **미검률** {_percent(by_key['miss_rate']['value'])}",
        f"- **유출** {result['escape_count']}건 (검증 갭 대비 {_percent(by_key['escape_rate']['value'])})",
    ] + ([f"- 유출 여부를 모르는 검증 갭 {len(result['escape_unknown'])}건"
          " (엔진 충족인데 `bulk_exclude_reasons` 칸이 없음, 유출 비율에서 뺌)"]
         if result.get("escape_unknown") else [])


def s9_lines(result):
    """S9(규격 코드만)는 엔진 1차에서 확인 필요(값 없음)가 맞는 답이라 따로 센다(한솔 결정 11/25)."""
    s9 = result.get("s9") or {"pairs": [], "metrics_without": []}
    lines = ["", "## S9 규격 코드만 (따로 집계)", ""]
    if not s9["pairs"]:
        return lines + ["- 없음"]
    lines += [f"- {g['requirement_id']}: 정답 {codes.VERDICT_KO[g['verdict']]} / 엔진 {codes.VERDICT_KO[e['verdict']]}"
              + (f" ({', '.join(e['reasons'])})" if e["reasons"] else "") for g, e in s9["pairs"]]
    by_key = {metric["key"]: metric for metric in s9["metrics_without"]}
    lines += ["", f"- S9를 뺀 검출률 {_percent(by_key['detection_rate']['value'])} ({_count(by_key['detection_rate'])}),"
              f" 과검률 {_percent(by_key['false_call_rate']['value'])} ({_count(by_key['false_call_rate'])})",
              "- 엔진 1차는 판정 기준표를 쓰지 않으므로 S9의 확인 필요(값 없음)는 예상한 답이다. 기준표 연결은 2차"]
    return lines


def threshold_lines(result):
    """짝 확신도 기준값별 일괄 확정 표(한솔 결정 B1). 지금 엔진 기준값은 0.8."""
    rows = result.get("threshold_table") or []
    lines = ["", "## 짝 확신도 기준값별 일괄 확정 (지금 엔진 0.8)", "",
             "| 기준값 | 일괄 확정 대상 | 자동화: 정답 충족 중 대상 | 유출: 검증 갭 중 대상 | 정답 확인 필요 중 대상 | 모름 |",
             "|---|---|---|---|---|---|"]
    for row in rows:
        mark = " (지금)" if abs(row["threshold"] - 0.8) < 1e-9 else ""
        rate = _percent(row["auto"] / row["gold_satisfied"]) if row["gold_satisfied"] else "-"
        lines.append(f'| {row["threshold"]:.1f}{mark} | {row["eligible"]} | {row["auto"]} / {row["gold_satisfied"]} ({rate}) | '
                     f'{row["escape"]} / {row["gold_gaps"]} | {row["needs_review"]} | {row["unknown"]} |')
    lines += ["", "- 같은 엔진 출력에서 기준값만 바꿔 다시 센 값이다. 기준값을 낮추면 연구원이 하나씩 보지 않아도 되는 충족(자동화)이 늘지만, "
              "검증 갭이 일괄 확정되는 유출도 늘 수 있다",
              "- 여러 행 합침·규격판 값 비교·연구원 추가 요구는 기준값과 상관없이 일괄 확정에서 빠진다. 확신도가 없는 조각은 대상으로 센다"]
    return lines


def detail_lines(result):
    lines = ["", "## 정답이 확인 필요인 요구 (검증 갭 지표에서 뺌)", ""]
    lines += [f"- {g['requirement_id']}: 엔진 {codes.VERDICT_KO[e['verdict']]}" for g, e in result["gold_needs_review"]]
    lines += ["- 없음"] if not result["gold_needs_review"] else []
    lines += ["", "## 한도 사례", ""]
    lines += [f"- {g['edge_case']} {g['requirement_id']}: 정답 {codes.VERDICT_KO[g['verdict']]} / 엔진 "
              f"{codes.VERDICT_KO[e['verdict']]}" for g, e in result["edge_cases"]]
    lines += ["- 없음"] if not result["edge_cases"] else []
    lines += s9_lines(result)
    joined = result["joined"]
    lines += ["", "## 추출 차이", ""]
    lines += _requirement_list("엔진이 뽑지 못한 요구", [g["requirement_id"] for g in joined["not_extracted"]])
    lines += _requirement_list("잘못 뽑은 요구", ["/".join(e["requirement_ids"]) for e in joined["spurious"]])
    return lines


def render(result, gold_labels, gold_path="", pred_path=""):
    """score() 결과를 한국어 마크다운 보고서 문자열로."""
    kappa = result["kappa"]
    lines = ["# 채점 보고서", "", f"- 정답: `{gold_path}`", f"- 엔진 출력: `{pred_path}`"]
    lines += summary_lines(result, gold_labels)
    lines += ["", "## 대표 숫자", ""] + headline_lines(result)
    lines += ["", "## 지표", ""] + metric_table(result["metrics"])
    lines += ["", "검토 건이 2개 미만이면 부트스트랩 구간은 `-`로 둔다."]
    lines += ["", "## 판정 혼동행렬", ""] + confusion_table(result["confusion"])
    lines += ["", f"Cohen's kappa: {'-' if kappa is None else f'{kappa:.3f}'}"]
    lines += ["", "## 이유 코드별 정밀도·검출률 (둘 다 부분 검증인 요구)", ""] + metric_table(result["per_reason"])
    lines += threshold_lines(result)
    lines += detail_lines(result)
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="정답셋과 엔진 출력을 채점해 마크다운 보고서를 낸다")
    parser.add_argument("--gold", required=True, help="정답셋 경로(.xlsx / 검토 건 폴더 / gold.json)")
    parser.add_argument("--pred", required=True, help="엔진 출력 JSON 경로")
    parser.add_argument("--case-id", default=None, help="정답·엔진 파일에 검토 건 ID가 없을 때 쓸 ID")
    parser.add_argument("--out", default=None, help="보고서를 저장할 .md 경로")
    args = parser.parse_args(argv)
    gold_labels = load_gold(args.gold, case_id=args.case_id)
    engine_records = load_engine(args.pred, case_id=args.case_id)
    text = render(score(gold_labels, engine_records), gold_labels, args.gold, args.pred)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
    sys.stdout.reconfigure(errors="replace")
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
