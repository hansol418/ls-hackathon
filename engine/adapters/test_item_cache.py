"""성적서 시험 항목 저장소의 파일 구현(로컬 개발·시연 준비용). 배포에서는 같은 인터페이스의 SupabaseTestItemCache를 쓴다.

파일 이름은 키의 지문이라 키에 어떤 글자가 와도 안전하다. 망가진 파일은 없던 것으로 보고 다시 읽게 한다.
"""

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

from engine.adapters.contract_json import condition_from_json, condition_to_json
from engine.usecases.ports import ExtractedTestItem, SourceLocation


class FileTestItemCache:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)

    def get(self, key: str) -> list[ExtractedTestItem] | None:
        path = self._path(key)
        if not path.is_file():
            return None
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            return [item_from_json(row) for row in rows]
        except (ValueError, KeyError, TypeError):
            return None

    def put(self, key: str, items: Sequence[ExtractedTestItem]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        rows = [item_to_json(item) for item in items]
        self._path(key).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    def _path(self, key: str) -> Path:
        return self.folder / f"{hashlib.sha256(key.encode('utf-8')).hexdigest()}.json"


def item_to_json(item: ExtractedTestItem) -> dict:
    source = {k: v for k, v in vars(item.source).items() if v is not None}
    return {
        "source": source,
        "text_original": item.text_original,
        "conditions": [condition_to_json(c) for c in item.conditions],
        "result": item.result,
        "label": item.label,
    }


def item_from_json(row: dict) -> ExtractedTestItem:
    return ExtractedTestItem(
        SourceLocation(**row["source"]),
        row["text_original"],
        tuple(condition_from_json(c) for c in row["conditions"]),
        row["result"],
        row.get("label", ""),
    )
