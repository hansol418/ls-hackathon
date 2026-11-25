"""성적서 시험 항목 저장소(파일). 같은 키면 같은 시험 항목을 돌려주고, 망가진 파일은 없던 것으로 본다."""

from engine.adapters.test_item_cache import FileTestItemCache
from engine.domain.models import Condition
from engine.usecases.ports import ExtractedTestItem, SourceLocation

ITEM = ExtractedTestItem(
    SourceLocation("DVPR-B", sheet="DVP&R", row=8, version="v2"),
    "T-01 | 저온보존시험 | ISO 16750-4:2010 | -40 ℃ 24시간 | 합",
    (Condition("temperature", min=-40.0, max=-40.0, unit="degC"), Condition("standard", value="ISO 16750-4", edition="2010")),
    "pass",
    "T-01",
)


def test_round_trip(tmp_path):
    cache = FileTestItemCache(tmp_path)
    cache.put("abc|claude:x|0.4.0", [ITEM])
    assert FileTestItemCache(tmp_path).get("abc|claude:x|0.4.0") == [ITEM]


def test_unknown_key_is_none(tmp_path):
    assert FileTestItemCache(tmp_path).get("nope") is None


def test_broken_file_is_treated_as_missing(tmp_path):
    cache = FileTestItemCache(tmp_path)
    cache.put("k", [ITEM])
    next(tmp_path.glob("*.json")).write_text("{broken", encoding="utf-8")
    assert cache.get("k") is None


def test_keys_with_odd_characters_make_safe_file_names(tmp_path):
    FileTestItemCache(tmp_path).put("a/b:c|d", [ITEM])
    assert all(".." not in p.name and "/" not in p.name for p in tmp_path.iterdir())
