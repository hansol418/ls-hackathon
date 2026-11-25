"""배포(Vercel)는 pyproject.toml의 의존성을, 로컬 설치는 requirements.txt를 읽는다. 둘이 어긋나면 배포에서만 import가 깨진다."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _requirements_lines() -> set[str]:
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    return {line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")}


def test_pyproject_dependencies_match_requirements_txt():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    declared = set(pyproject["project"].get("dependencies", []))

    assert declared == _requirements_lines()
