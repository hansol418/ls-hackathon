"""파일 이름 → (문서 번호, 판). "HVR-C-2026 Rev.A.docx" → ("HVR-C-2026", "Rev.A").

정현 정답셋의 원문 위치 표기(document_id와 version을 나눠 적음, 정답셋-모양 4절)와 같게 하려는 것이다.
개발용 실행 명령과 분석 결과 저장(서버)이 같은 규칙을 쓴다.
"""

import re
from pathlib import Path

from engine.adapters.readers import SUPPORTED

_VERSIONED = re.compile(r"^(?P<id>.+?)\s+(?P<version>(?:Rev\.?|Issue|Ver\.?|v)\s*\S+)$", re.IGNORECASE)


def split_document_name(name: str) -> tuple[str, str | None]:
    stem = name[: -len(Path(name).suffix)] if Path(name).suffix.lower() in SUPPORTED else name
    match = _VERSIONED.match(stem.strip())
    return (match.group("id"), match.group("version")) if match else (stem.strip(), None)
