"""파일 어댑터: 정답셋·엔진 출력(JSON)과 샘플 정답 엑셀을 읽어 채점용 dict로 바꾼다.

이 패키지에서 파일을 여는 곳은 여기 한 곳뿐이다. 엑셀 읽기는 eval/xlsx_reader.py에 나눠 두었다.
"""

import json
from pathlib import Path

from eval import normalize
from eval.xlsx_reader import load_gold_xlsx

_ENGINE_LIST_KEYS = ("requirements", "results", "matches", "verdicts")


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _as_list(value, wrapper_key):
    """리스트이거나 {wrapper_key: [...]} 모양인 값을 리스트로."""
    if isinstance(value, dict):
        return list(value.get(wrapper_key) or [])
    return list(value or [])


def _gold_from_case_object(case_object, requirements=None, case_id=None):
    """gold.json 한 개(+ requirements.json)를 normalize 된 정답 라벨 목록으로."""
    current_case = case_id or case_object.get("case_id") or ""
    requirements = list(requirements or []) + list(case_object.get("requirements") or [])
    source_by_id = {req.get("requirement_id"): req for req in requirements}
    labels = []
    for label in case_object.get("labels") or []:
        merged = dict(label)
        requirement = source_by_id.get(label.get("requirement_id"), {})
        merged.setdefault("source", requirement.get("source"))
        merged.setdefault("origin", requirement.get("origin"))
        labels.append(normalize.normalize_gold(merged, current_case))
    return labels


def _gold_from_case_dir(folder, case_id=None):
    folder = Path(folder)
    case_info = read_json(folder / "case.json") if (folder / "case.json").exists() else {}
    requirements = []
    if (folder / "requirements.json").exists():
        requirements = _as_list(read_json(folder / "requirements.json"), "requirements")
    gold_object = read_json(folder / "gold.json")
    resolved_case = case_id or gold_object.get("case_id") or case_info.get("case_id") or folder.name
    return _gold_from_case_object(gold_object, requirements, resolved_case)


def load_gold(path, case_id=None):
    """정답셋을 읽는다. 받는 모양: 샘플 엑셀(.xlsx), 검토 건 폴더(gold.json + requirements.json),
    검토 건 폴더들을 담은 상위 폴더, gold.json 하나 또는 그 목록."""
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        return load_gold_xlsx(path, case_id=case_id or "EV-SAMPLE")
    if path.is_dir():
        if (path / "gold.json").exists():
            return _gold_from_case_dir(path, case_id)
        case_dirs = sorted(child for child in path.iterdir() if (child / "gold.json").exists())
        if not case_dirs:
            raise FileNotFoundError(f"{path} 안에 gold.json이 있는 검토 건 폴더가 없습니다")
        return [label for folder in case_dirs for label in _gold_from_case_dir(folder)]
    content = read_json(path)
    case_objects = content if isinstance(content, list) else [content]
    return [label for case_object in case_objects for label in _gold_from_case_object(case_object, case_id=case_id)]


def _merge_engine_case(case_object):
    """requirements / matches / verdicts처럼 나뉜 목록을 requirement_id로 합친다(PR #6 3~5절)."""
    merged = {}
    for list_key in _ENGINE_LIST_KEYS:
        for entry in case_object.get(list_key) or []:
            requirement_id = entry.get("requirement_id")
            if requirement_id is None:
                raise ValueError(f"엔진 출력의 '{list_key}' 항목에 requirement_id가 없습니다: {entry}")
            merged.setdefault(requirement_id, {"requirement_id": requirement_id}).update(entry)
    return list(merged.values())


def engine_records_from_object(content, case_id=None):
    """엔진 출력 JSON 값(dict 또는 list)을 normalize 된 엔진 요구 목록으로."""
    if isinstance(content, dict):
        content = [content]
    records = []
    for item in content:
        if "requirement_id" in item:
            records.append(normalize.normalize_engine(item, case_id or ""))
            continue
        item_case = case_id or item.get("case_id") or ""
        records.extend(normalize.normalize_engine(raw, item_case) for raw in _merge_engine_case(item))
    return records


def load_engine(path, case_id=None):
    """엔진 판정 결과 JSON을 읽는다."""
    return engine_records_from_object(read_json(path), case_id)
