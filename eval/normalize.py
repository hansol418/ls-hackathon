"""정답 라벨과 엔진 출력(문서 모양의 dict)을 채점용 단순 dict로 바꾼다.

파일을 읽지 않는다. 파일은 eval/io.py가 읽어 이 모듈에 넘긴다.
"""

import re

from eval import codes

_SECTION_PREFIX = re.compile(r"^(§|sec\.?|section|절)\s*", re.IGNORECASE)


def location_key(source, case_id=""):
    """원문 위치 키 = (검토 건 ID, 문서 ID, 절 또는 쪽·셀·행). 위치가 없으면 None.

    요구 번호는 엔진과 정답이 다를 수 있어서 쓰지 않는다(정답셋-모양 6절 1번).
    """
    if not isinstance(source, dict):
        return None
    document_id = str(source.get("document_id") or "").strip()
    place = _place_of(source)
    if not document_id or place is None:
        return None
    return (str(case_id or "").strip(), document_id, place)


def _place_of(source):
    section = source.get("section")
    if section not in (None, ""):
        cleaned = _SECTION_PREFIX.sub("", str(section).strip()).replace(" ", "")
        place = f"section:{cleaned.rstrip('.')}"
        # 한 절에 요구(shall 문장)가 여럿이면 셀·문장 번호로 나눈다. 없으면 절만 쓴다
        cell = source.get("cell")
        if cell not in (None, ""):
            place += f"|cell:{_plain(cell)}"
        return place
    for field in ("page", "cell", "row"):
        value = source.get(field)
        if value not in (None, ""):
            sheet = source.get("sheet")
            prefix = f"{str(sheet).strip()}!" if sheet and field != "page" else ""
            return f"{field}:{prefix}{_plain(value)}"
    return None


def _plain(value):
    """위치 값 정리: 앞뒤 공백 제거, 12와 12.0과 "12"를 같게."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].lstrip("-").isdigit():
        text = text[:-2]
    return text


def _id_list(values):
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    result = []
    for value in values:
        if isinstance(value, dict):
            value = value.get("test_item_id")
        if value not in (None, ""):
            result.append(str(value).strip())
    return result


def _verdict(raw, where):
    verdict = codes.verdict_from_text(raw)
    if verdict is None:
        raise ValueError(f"{where}: 판정 값 '{raw}'을(를) 알 수 없습니다. {codes.VERDICTS} 중 하나여야 합니다")
    return verdict


def _reasons(raw):
    if not raw:
        return []
    if isinstance(raw, str):
        raw = re.split(r"[,;·/]", raw)
    return sorted({codes.reason_from_text(item) for item in raw if str(item).strip()})


def parse_bulk_should_exclude(raw):
    """정답의 일괄 제외 칸을 True/False/None으로. 짝 확신도 사유는 엔진 값이라 무시한다."""
    if raw is None or isinstance(raw, bool):
        return raw
    if isinstance(raw, (list, tuple)):
        return bool([item for item in raw if item != codes.CONFIDENCE_BELOW_THRESHOLD])
    text = str(raw).strip().lower()
    if text in ("yes", "y", "true", "예", "o"):
        return True
    if text in ("no", "n", "false", "아니오", "x"):
        return False
    return None


def normalize_gold(label, case_id=""):
    """gold.json의 labels 한 줄(+ requirements.json의 source)을 채점용 dict로."""
    where = f"정답 {label.get('requirement_id')}"
    gold_extra = label.get("gold") or {}
    match = label.get("match") or {}
    return {
        "case_id": str(label.get("case_id") or case_id or ""),
        "requirement_id": label.get("requirement_id"),
        "source": label.get("source"),
        "origin": label.get("origin"),
        "verdict": _verdict(label.get("verdict"), where),
        "reasons": _reasons(label.get("reasons")),
        "missing_conditions": list(label.get("missing_conditions") or []),
        "match_ids": _id_list(match.get("test_item_ids")),
        "hard_negatives": _id_list(match.get("hard_negatives")),
        "gap_id": gold_extra.get("gap_id"),
        "intended_gap": gold_extra.get("intended_gap"),
        "edge_case": gold_extra.get("edge_case"),
        "bulk_should_exclude": parse_bulk_should_exclude(gold_extra.get("bulk_should_exclude")),
        "label_status": gold_extra.get("label_status"),
    }


def _candidates(record):
    raw = record.get("candidates")
    if raw is None:
        raw = record.get("matches") or []
    ranked = []
    for position, item in enumerate(raw):
        if isinstance(item, dict):
            test_id, confidence = item.get("test_item_id"), item.get("confidence")
        else:
            test_id, confidence = item, None
        if test_id not in (None, ""):
            score = float(confidence) if confidence is not None else 0.0
            ranked.append((str(test_id).strip(), score, position))
    ranked.sort(key=lambda entry: (-entry[1], entry[2]))
    return [(test_id, score) for test_id, score, _ in ranked]


def normalize_engine(record, case_id=""):
    """엔진 출력 요구 하나를 채점용 dict로.

    고른 짝은 `matches`, 없으면 판정 API(`/api/py/judge`)의 `used_test_item_ids`, 그것도 없으면
    후보 1순위로 본다.
    """
    where = f"엔진 {record.get('requirement_id')}"
    candidates = _candidates(record)
    if "matches" in record and record.get("matches") is not None:
        chosen = _id_list(record.get("matches"))
    elif record.get("used_test_item_ids") is not None:
        chosen = _id_list(record.get("used_test_item_ids"))
    else:
        chosen = [candidates[0][0]] if candidates else []
    return {
        "case_id": str(record.get("case_id") or case_id or ""),
        "requirement_id": record.get("requirement_id"),
        "source": record.get("source"),
        "origin": record.get("origin"),
        "verdict": _verdict(record.get("verdict"), where),
        "reasons": _reasons(record.get("reasons")),
        "missing_conditions": list(record.get("missing_conditions") or []),
        "candidates": candidates,
        "matches": chosen,
        # 칸이 없으면 None(일괄 확정 대상인지 모름), 빈 목록이면 일괄 확정 대상
        "bulk_exclude_reasons": (None if record.get("bulk_exclude_reasons") is None
                                 else sorted(set(record["bulk_exclude_reasons"]))),
    }


def condition_signature(condition):
    """빠진 조건 하나를 비교용 튜플로. 키 + 빠진 끝(하한·상한, 경계 포함 여부)·값·항목 기준.

    단위는 비교하지 않는다(기준 단위로 바꿔 적는다는 전제, 정답셋-모양 4.1절).
    예전 PR #6 모양(`uncovered`)도 받아 평평한 표기로 바꾼다.
    """
    key = str(condition.get("key", "")).strip()
    if condition.get("missing_items") is not None:
        items = frozenset(str(item).strip() for item in condition["missing_items"])
        return (key, "items", items)
    body = condition.get("uncovered") if isinstance(condition.get("uncovered"), dict) else condition
    low, high = body.get("min"), body.get("max")
    if low is None and high is None and body.get("value") is not None:
        low = high = body.get("value")
    return (
        key,
        "range",
        _number(low),
        bool(body.get("min_inclusive", True)) if low is not None else None,
        _number(high),
        bool(body.get("max_inclusive", True)) if high is not None else None,
    )


def _number(value):
    if value is None:
        return None
    try:
        return round(float(value), 9)
    except (TypeError, ValueError):
        return str(value).strip()
