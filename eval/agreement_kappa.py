"""평가자 간 일치도(판정 기준서 6절): 두 번째 평가자 라벨 양식을 만들고, 정답과 비교해 kappa를 낸다.

    python -m eval.agreement_kappa sheet --out 라벨-양식.xlsx      # 논의하지 않은 요구만 담은 빈 양식
    python -m eval.agreement_kappa compare --labels 원준-라벨.xlsx  # 정답과 비교한 마크다운

양식에는 요구 문장만 넣고 정답(판정·짝·이유)은 넣지 않는다. 논의한 요구 목록은 eval/agreement.md 1절 표에서 읽는다.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from eval import codes
from eval.stats import cohen_kappa
from eval.xlsx_reader import split_ids

ROOT = Path(__file__).resolve().parent
LABEL_COLUMNS = ["검토 건", "요구 ID", "원문 위치", "요구 문장", "짝 시험", "판정", "이유", "빠진 조건", "한도 사례", "확신(상·중·하)", "메모"]
_DISCUSSED_ROW = re.compile(r"^\|\s*(C-DEV-\d+)\s*\|\s*([^|]+?)\s*\|")


def read_discussed(agreement_md):
    """agreement.md 1절 표의 (검토 건, 요구 ID) 묶음."""
    discussed = set()
    for line in Path(agreement_md).read_text(encoding="utf-8").splitlines():
        found = _DISCUSSED_ROW.match(line)
        if found:
            discussed |= {(found.group(1), rid.strip()) for rid in found.group(2).split(",") if rid.strip()}
    return discussed


def read_dev_set(dev_dir):
    """{(검토 건, 요구 ID): {"requirement": ..., "gold": ...}}, 검토 건·문서 순서대로."""
    cases = {}
    for case_dir in sorted(Path(dev_dir).iterdir()):
        if not (case_dir / "gold.json").exists():
            continue
        golds = {g["requirement_id"]: g for g in json.loads((case_dir / "gold.json").read_text(encoding="utf-8"))["labels"]}
        for requirement in json.loads((case_dir / "requirements.json").read_text(encoding="utf-8"))["requirements"]:
            key = (case_dir.name, requirement["requirement_id"])
            cases[key] = {"requirement": requirement, "gold": golds[requirement["requirement_id"]]}
    return cases


def write_sheet(dev_dir, discussed, out_path):
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "라벨"
    sheet.append(LABEL_COLUMNS)
    rows = 0
    for (case_id, rid), entry in read_dev_set(dev_dir).items():
        if (case_id, rid) in discussed:
            continue
        source = entry["requirement"]["source"]
        where = f'{source["document_id"]} {source.get("version") or ""} §{source["section"]}'.replace("  ", " ")
        sheet.append([case_id, rid, where, entry["requirement"]["text_original"]] + [""] * (len(LABEL_COLUMNS) - 4))
        rows += 1
    guide = workbook.create_sheet("안내")
    guide.append(["판정", " / ".join(codes.VERDICT_KO.values())])
    guide.append(["이유", " / ".join(codes.REASON_KO.values()) + " (여럿이면 쉼표)"])
    guide.append(["짝 시험", "시험 번호를 쉼표로(예: DV-D02, DV-D03). 없으면 빈칸"])
    guide.append(["기준", "docs/라벨링-지침서.md. 정답(gold.json)과 eval/dev/README.md는 보지 않는다"])
    workbook.save(out_path)
    return rows


def read_labels(path):
    import openpyxl

    rows = list(openpyxl.load_workbook(path, data_only=True, read_only=True)["라벨"].iter_rows(values_only=True))
    index = {name: rows[0].index(name) for name in LABEL_COLUMNS if name in rows[0]}
    labels = {}
    for row in rows[1:]:
        verdict = codes.verdict_from_text(row[index["판정"]]) if row[index["판정"]] else None
        if not row[index["요구 ID"]] or verdict is None:
            continue
        reasons = {codes.reason_from_text(part) for part in str(row[index["이유"]] or "").split(",") if part.strip()}
        labels[(str(row[index["검토 건"]]).strip(), str(row[index["요구 ID"]]).strip())] = {
            "verdict": verdict, "reasons": reasons - {None}, "matches": set(split_ids(row[index["짝 시험"]]))}
    return labels


def agreement(dev_set, labels, keys):
    """keys 요구만 비교: kappa, 판정 일치, 짝 일치, 둘 다 부분 검증일 때 이유 일치, 갈린 요구."""
    matrix = {g: Counter() for g in codes.VERDICTS}
    same_match = same_reason = both_partial = 0
    split = []
    for key in keys:
        gold, label = dev_set[key]["gold"], labels[key]
        matrix[gold["verdict"]][label["verdict"]] += 1
        same_match += set(gold["match"]["test_item_ids"]) == label["matches"]
        if gold["verdict"] == label["verdict"] == codes.PARTIAL:
            both_partial += 1
            same_reason += set(gold["reasons"]) == label["reasons"]
        if gold["verdict"] != label["verdict"]:
            split.append((key, gold["verdict"], label["verdict"]))
    agree = sum(matrix[v][v] for v in codes.VERDICTS)
    return {"n": len(keys), "kappa": cohen_kappa(matrix, codes.VERDICTS), "verdict_agree": agree,
            "match_agree": same_match, "reason_agree": (same_reason, both_partial), "split": split}


def render(dev_dir, labels_path, discussed):
    dev_set, labels = read_dev_set(dev_dir), read_labels(labels_path)
    labeled = [key for key in dev_set if key in labels]
    lines = ["# 평가자 간 일치도", "", f"- 라벨: `{labels_path}` / 정답: `{dev_dir}`", ""]
    lines += ["| 범위 | 요구 | kappa | 판정 일치 | 짝 일치 | 이유 일치(둘 다 부분 검증) |", "|---|---|---|---|---|---|"]
    for title, keys in (("전체", labeled), ("논의한 요구 뺌", [k for k in labeled if k not in discussed])):
        r = agreement(dev_set, labels, keys)
        kappa = "-" if r["kappa"] is None else f'{r["kappa"]:.3f}'
        lines.append(f'| {title} | {r["n"]} | {kappa} | {r["verdict_agree"]} | {r["match_agree"]} | '
                     f'{r["reason_agree"][0]} / {r["reason_agree"][1]} |')
    lines += ["", "## 판정이 갈린 요구", ""]
    split = agreement(dev_set, labels, labeled)["split"]
    lines += [f"- {case} {rid}: 정답 {codes.VERDICT_KO[g]} / 라벨 {codes.VERDICT_KO[p]}" for (case, rid), g, p in split]
    return "\n".join(lines + (["- 없음"] if not split else [])) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="평가자 간 일치도 양식 만들기·비교")
    parser.add_argument("action", choices=["sheet", "compare"])
    parser.add_argument("--dev", default=str(ROOT / "dev"))
    parser.add_argument("--agreement", default=str(ROOT / "agreement.md"))
    parser.add_argument("--out", help="sheet: 만들 양식 .xlsx")
    parser.add_argument("--labels", help="compare: 채운 양식 .xlsx")
    args = parser.parse_args(argv)
    discussed = read_discussed(args.agreement)
    sys.stdout.reconfigure(errors="replace")
    if args.action == "sheet":
        print(f"{write_sheet(args.dev, discussed, args.out)}개 요구를 {args.out}에 적었습니다(논의한 요구 {len(discussed)}개 뺌)")
    else:
        sys.stdout.write(render(args.dev, args.labels, discussed))


if __name__ == "__main__":
    main()
