"""비교 기준선: 단순 단어 일치 방식 (정답셋-모양 7절 "비교 기준" ①).

요구 문장과 시험 행 글의 낱말이 얼마나 겹치는지만 보고, 가장 많이 겹치는 시험 행을 짝으로 고른다.
겹침이 기준 이상이면 충족, 아니면 누락. 조건·숫자 비교는 하지 않는다. "엔진이 이 방식보다
나은가"를 보이려는 바닥 점수다.

실행 예:
  python -m eval.baseline_keyword --xlsx <샘플-정답.xlsx> --sheet "DVP&R (가)" --out baseline.json
"""

import argparse
import json
import re

from eval import codes

DEFAULT_THRESHOLD = 0.3
TOP_K = 3
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)


def tokenize(text):
    """소문자 낱말 집합. 숫자의 천 단위 쉼표는 지워 '1,000'과 '1000'을 같게 본다."""
    cleaned = re.sub(r"(?<=\d),(?=\d{3})", "", str(text or "").lower())
    return set(_TOKEN.findall(cleaned))


def overlap_score(requirement_tokens, test_tokens):
    """요구 낱말 중 시험 행에도 나온 비율(|요구 ∩ 시험| ÷ |요구|)."""
    if not requirement_tokens:
        return 0.0
    return len(requirement_tokens & test_tokens) / len(requirement_tokens)


def predict_one(requirement, test_rows, threshold=DEFAULT_THRESHOLD):
    """요구 하나에 대한 엔진 출력 모양의 예측."""
    requirement_tokens = tokenize(requirement.get("text_original"))
    scored = []
    for position, row in enumerate(test_rows):
        score = overlap_score(requirement_tokens, tokenize(row.get("text_original")))
        scored.append((score, -position, row["test_item_id"]))
    scored.sort(reverse=True)
    candidates = [{"test_item_id": test_id, "confidence": round(score, 4)} for score, _, test_id in scored[:TOP_K]]
    best_score = scored[0][0] if scored else 0.0
    satisfied = best_score >= threshold
    return {
        "requirement_id": requirement["requirement_id"],
        "case_id": requirement.get("case_id"),
        "source": requirement.get("source"),
        "verdict": codes.SATISFIED if satisfied else codes.MISSING,
        "reasons": [],
        "missing_conditions": [],
        "candidates": candidates,
        "matches": [candidates[0]["test_item_id"]] if satisfied else [],
        "bulk_exclude_reasons": [],
    }


def predict(requirements, test_rows, threshold=DEFAULT_THRESHOLD):
    """요구 목록 전체에 대한 예측 목록."""
    return [predict_one(requirement, test_rows, threshold) for requirement in requirements]


def main(argv=None):
    from eval.xlsx_reader import load_requirements_xlsx, load_test_rows_xlsx

    parser = argparse.ArgumentParser(description="단순 단어 일치 기준선 예측을 만든다")
    parser.add_argument("--xlsx", required=True, help="요구 목록·DVP&R 시트가 있는 샘플 엑셀")
    parser.add_argument("--sheet", default="DVP&R (가)", help="시험 행 시트 이름(앞부분)")
    parser.add_argument("--case-id", default="EV-SAMPLE")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--out", required=True, help="엔진 출력 모양 JSON을 쓸 경로")
    args = parser.parse_args(argv)
    requirements = load_requirements_xlsx(args.xlsx)
    for requirement in requirements:
        requirement["case_id"] = args.case_id
    output = {"case_id": args.case_id, "requirements": predict(requirements, load_test_rows_xlsx(args.xlsx, args.sheet),
                                                               args.threshold)}
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(output, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
