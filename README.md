# LS 해커톤: 요구↔시험 대조 도구

고객 요구 문서와 시험 문서(또는 기반 제품의 기존 시험 결과)를 대조해, 시험이 빠졌거나 일부만 검증된 요구사항을 찾는다. 문제와 범위는 [docs/문제정의.md](docs/문제정의.md), 스택은 [docs/adr/0001-stack-nextjs-python-supabase.md](docs/adr/0001-stack-nextjs-python-supabase.md)를 본다.

## 구조
| 경로 | 내용 |
|---|---|
| `app/` | 화면(Next.js App Router) |
| `api/index.py` | 엔진 API 진입점(FastAPI, Vercel Python 함수). 경로는 `/api/py/*` |
| `engine/` | 판정 엔진 Python 패키지(만들 예정) |
| `tests/` | Python 시험(pytest) |
| `docs/` | 문제정의, ERD, 판정 결과 모양, ADR, 의논 기록 |

## 처음 받았을 때
Windows 기준. Node 24, Python 3.11이 필요하다.

```bash
npm install
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
```

## 확인 명령 (실제로 돌려 본 것)
```bash
npm run lint
npm run build
.venv/Scripts/python -m pytest
```

## 로컬 실행
터미널 두 개를 연다.

```bash
# 1) 엔진 (http://127.0.0.1:8000)
.venv/Scripts/python -m uvicorn api.index:app --port 8000

# 2) 화면 (http://localhost:3000)
npm run dev
```

- 화면의 `/api/py/*` 요청은 개발 중에는 엔진(8000번)으로 간다. 엔진을 켜지 않으면 `/api/py/*`는 500이 난다.
- 확인: http://localhost:3000/api/py/health → `{"status":"ok"}`, 엔진 API 문서는 http://localhost:3000/api/py/docs

## 비밀 값
`.env`는 저장소에 올리지 않는다. 필요한 키 이름은 `.env.example`에 적는다(Supabase 연결 때 추가).
