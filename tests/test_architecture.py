"""업무 규칙(engine/domain)은 바깥(파일·네트워크·프레임워크·AI)의 이름을 모른다(.claude/rules/code.md, Plan 2장)."""

import ast
import sys
from pathlib import Path

DOMAIN = Path(__file__).resolve().parents[1] / "engine" / "domain"
ALLOWED_STDLIB = {"dataclasses", "typing", "math", "__future__", "enum", "itertools", "functools", "collections", "re"}


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
    return names


def test_domain_exists():
    assert any(DOMAIN.glob("*.py"))


def test_domain_imports_only_itself_and_plain_stdlib():
    for path in DOMAIN.glob("*.py"):
        for name in _imported_modules(path):
            top = name.split(".")[0]
            inside = name.startswith("engine.domain")
            plain_stdlib = top in ALLOWED_STDLIB and top in sys.stdlib_module_names
            assert inside or plain_stdlib, f"{path.name}이 바깥 모듈 {name}을 가져온다"
