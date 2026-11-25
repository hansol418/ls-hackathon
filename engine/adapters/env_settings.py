"""환경변수(.env) 읽기. 모델 이름처럼 결과를 바꾸는 값은 코드에 기본값을 두지 않고 .env에서만 정한다(한솔 결정 2026-11-25)."""

import os


class SettingMissing(ValueError):
    """필요한 환경변수가 없거나 비어 있다. 메시지에 위치·원인·해결 힌트가 있다."""


def required_env(name: str, example: str) -> str:
    value = (os.environ.get(name) or "").strip()
    if not value:
        raise SettingMissing(
            f"환경변수 {name}가 비어 있음. 프로젝트 폴더의 .env(배포는 Vercel 환경변수)에 "
            f"'{name}={example}'처럼 적어 주세요. 예시는 .env.example에 있습니다."
        )
    return value


def optional_env(name: str, default: str) -> str:
    return (os.environ.get(name) or "").strip() or default
