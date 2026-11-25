# Plan: 엔진 속도 2차

| 항목 | 내용 |
|---|---|
| 상태 | **구현** (2026-11-25 승인, 같은 날 main 병합 PR #21·배포 실측) |
| 날짜 | 2026-11-25 |
| 입력 | [Spec-engine-speed.md](Spec-engine-speed.md), [Intent.md](Intent.md) |
| 참고 | [Plan.md](Plan.md)(엔진 1차, 구조·계약), [ERD.md](ERD.md)(변경 없음), `.claude/rules/code.md` |

**요약:** 요구·시험 문서 조각을 "같은 조항은 한 묶음" 규칙으로 나눠 AI를 동시에 부르고, 짝 맞추기도 요구사항 묶음으로 나눠 동시에 부른다. 나누기 규칙은 순수 함수로 먼저 시험해 굳힌다. 전압 이름 규칙을 지시문에 넣고 지시문 버전을 올린다. 요구 문서만·시험 문서만 읽는 요청을 더하고, 기존 요청은 그대로 둔다.

## 1. 기술과 버전
2026-11-25 확인. **새 라이브러리 없음.**

| 항목 | 값 | 확인 |
|---|---|---|
| Python | 로컬 3.11.9(`.venv`), `requires-python >=3.11`, Vercel 실행 3.12(실행 로그) | `python --version`, pyproject, Vercel 로그 |
| 동시 실행 | 표준 라이브러리 `concurrent.futures.ThreadPoolExecutor`(1차의 문서 동시 읽기·설명 8개 동시와 같은 방식) | `extraction.py`, `explaining.py` |
| AI | Claude `claude-opus-5-5`·effort `low`(.env·Vercel), 대체 Gemini. 호출당 최대 출력 16,000 토큰 | `.env`, `claude_call.py` `MAX_TOKENS` |
| Claude 한도 | 요청 분당 13,000회, 출력 토큰 분당 2,000,000개 | 2026-11-25 응답 머리글 |
| 지시문 버전 | 지금 0.4.0 → 0.5.0 | `ai_prompts.py` `PROMPT_VERSION` |

## 2. 구조와 파일
### 파일 트리 (신규·변경만)
```
engine/usecases/batching.py        신규. 조각을 "같은 조항은 한 묶음"으로 나누기, 묶음을 동시에 돌려 순서대로 모으기(순수·표준 라이브러리)
engine/usecases/extraction.py      변경. 요구·시험 읽기를 묶음으로 나눠 동시에. 요구만·시험만 읽기 함수
engine/usecases/analyze.py         (변경 없음: 단계 C를 되돌림)
engine/adapters/ai_fallback.py     변경. 쓴 제공사 목록 기록에 잠금(동시 호출에서 이름 중복 방지)
engine/adapters/ai_prompts.py      변경. 인가·공급 전압 규칙 한 줄, PROMPT_VERSION 0.5.0
engine/adapters/analyze_request.py 변경. 요구만·시험만 읽기 요청 모양(기존 ExtractRequest 그대로)
api/index.py                       변경. /api/py/analyze/extract/requirements, /api/py/analyze/extract/tests 추가
tests/test_batching.py             신규. 나누기·모으기 경계값, 묶음 실패
tests/test_analyze_usecase.py      변경. 나눠 읽기·나눠 짝 맞추기(가짜 AI)
tests/test_api_analyze.py          변경. 새 요청 두 개, 기존 요청 그대로
docs/engine-api.md                 신규. 화면(원준)용 요청 순서와 예시, 단계별로 띄우는 법
```
`extraction.py`(93줄)는 늘어나도 200줄 안쪽으로 본다. 넘으면 요구·시험 읽기를 파일로 나눈다.

### 의존 방향
`batching.py`는 usecases 층, 표준 라이브러리와 `ports.py`의 `TextChunk`만 안다. AI·FastAPI·파일을 모른다(`test_architecture.py`가 강제). API는 usecases 함수를 부르기만 한다.

### 데이터
DB 변경 없음. 성적서 저장소(`test_item_extractions`)는 열쇠에 지시문 버전이 들어 있어 0.5.0부터 새로 읽고 쌓인다. 0.4.0 행은 쓰이지 않고 남는다(지우는 것은 묻고 한다).

### 계약
| 요청 | 받는 것 | 돌려주는 것 |
|---|---|---|
| `POST /api/py/analyze/extract`(기존, 그대로) | `case_kind`, `requirement_document`, `test_documents` | `requirements`, `test_items`, `document_errors`, `ai` |
| `POST /api/py/analyze/extract/requirements`(신규) | `case_kind`, `requirement_document` | `requirements`, `document_errors`, `ai` |
| `POST /api/py/analyze/extract/tests`(신규) | `case_kind`, `test_documents` | `test_items`, `document_errors`, `ai` |

- 오류 코드는 1차와 같다(400 `INPUT_INVALID`, 502 `AI_FAILED`, 500 `AI_SETTINGS_MISSING`). 묶음 실패는 `AI_FAILED`, `where`는 `extract`·`match`.
- 화면 순서(사용법 문서에 적는다): 요구만·시험만 두 요청을 **동시에** 보낸다 → 요구 목록을 먼저 띄운다 → 둘 다 오면 match → judge(판정 표시) → explain.
- 시험 항목 번호: 시험만 읽기도 기존과 같이 문서의 시험 번호를 그대로 쓴다. 요구사항 번호는 요구만 읽기 안에서 R-001부터 매긴다(따로 읽기 결과를 합쳐도 한 번에 읽기와 같다, SC-107).

### 구조 결정
- **나누는 단위:** 리더가 이미 문단·표 행 단위로 조각을 만든다. 절 번호가 같은 조각은 **문서 어디에 있든** 한 덩어리(처음 나온 자리 순서)로 보고, 덩어리를 묶음 기준(조각 수) 안에서 채운다. 절 번호가 없는 조각(머리말, Excel 행)은 한 조각이 한 덩어리다. (처음엔 이어진 조각만 묶었으나 C-DEV-03 검증 방법 대조표 때문에 바꿈, 2026-11-25)
- **묶음 기준 값:** **3**(2026-11-25 로컬 실측, 2·3·4·6·8 비교. 2는 1건 틀림). 동시 호출 상한은 8(설명 단계와 같음).
- **합치기:** 묶음 순서 = 문서 순서. AI가 돌려준 `chunk_index`는 묶음 안 번호라 묶음 시작 위치를 더해 원래 조각을 가리킨다.
- **제공사 섞임 방지(2026-11-25 코드 확인):** `FallbackAsker`는 키 문제(401·402·403)일 때만 넘어가고, 키 문제는 같은 키를 쓰는 모든 동시 호출에서 함께 나므로 묶음마다 제공사가 섞이지 않는다. 1차도 이미 문서 2개·설명 8개를 동시에 부르고 있다. 남은 틈은 쓴 제공사 목록(`providers_used`)에 같은 이름이 두 번 들어갈 수 있는 것뿐이라, 단계 B에서 잠금 한 줄과 시험을 더한다.

## 3. 단계별 접근
각 단계 끝에 전체 pytest를 돌린다. 단계마다 로컬 커밋(커밋은 먼저 묻는다).

### 단계 A: 나누기 규칙 (FR-101~104 / SC-101)
시험 먼저: `test_batching.py`에 조각 0·1·기준과 같은 수·기준+1, 같은 절이 이어진 조각, 절 없는 조각, 모은 순서·`chunk_index` 되돌리기, 묶음 하나 실패 시 예외. 실패를 확인한 뒤 `batching.py`를 만든다.
**끝 확인:** `pytest tests/test_batching.py` 통과, 아키텍처 시험 통과.

### 단계 B: 문서 나눠 읽기 (FR-101·105·106·113 / SC-102, SC-109, SC-104 일부)
시험 먼저: `test_analyze_usecase.py`에 가짜 AI로 "묶음마다 한 번 호출, 결과 순서·번호 보존, 두 번째 묶음 실패면 AI_FAILED". `FallbackAsker`의 쓴 제공사 목록에 잠금을 더한다(동시 기록 시험 먼저). **FR-113:** `FallbackAsker`가 호출마다 쓴 제공사를 기록하고, usecase는 단계 시작 때 기록 위치를 표시해 두었다가 단계가 끝난 뒤 그 사이에 두 제공사가 섞였으면 단계를 다시 돌린다(전환은 머무르므로 두 번째는 모두 대체 제공사). usecase는 이 기록을 `ports.py`의 작은 인터페이스로만 안다(제공사 이름·SDK를 모름). 로컬에서 묶음 기준 4·6·8로 C-DEV-02를 `run_case --no-cache`로 재서 기준을 고른다.
**끝 확인:** 시험 통과, 로컬 측정표(묶음 기준별 읽기 시간).

### 단계 C: 짝 맞추기 나눠 동시에 (FR-107 / SC-103) — **되돌림(2026-11-25)**
경계 사례 C-05가 나눠 짝 맞추기에서 3번 중 2번 바뀌어(한 번에는 3번 모두 정답) `git revert`로 되돌리고 FR-107을 철회했다. 아래는 원래 계획.
시험 먼저: 요구 20개 가짜 입력 → 결과 20개, 호출마다 시험 항목 전체. 구현.
**끝 확인:** 시험 통과, 로컬 측정(짝 맞추기 시간).

### 단계 D: 전압 이름 규칙과 정확도 (FR-108·109 / SC-104)
C-15는 이미 개발용 정답(C-DEV-02, 충족)에 있어 그것이 "먼저 넣은 틀린 사례"다. 지시문 규칙(전압 구분, 대조표 행 FR-114)과 0.5.0은 나눠 읽기 정확도 때문에 단계 B에서 먼저 넣었다. 저장소를 끄고 C-DEV-02·C-DEV-03을 두 번씩 돌려 정답과 비교하고, T-16 전압 키를 확인한다. 하나라도 하한 아래면 원인을 찾고, 나누기 때문이면 그 단계를 되돌린다.
**끝 확인:** 4번 실행 모두 16/16·16/17·유출 0. 결과를 `docs/qa/`에 기록.

### 단계 E: 요구만·시험만 읽기 요청 (FR-110~112 / SC-107)
시험 먼저: `test_api_analyze.py`에 두 요청, 따로 읽기를 합친 결과 = 한 번에 읽기 결과(가짜 AI), 기존 요청 그대로. 구현. `docs/engine-api.md`에 화면 순서와 예시를 쓴다.
**끝 확인:** 시험 통과, 로컬 uvicorn에 C-DEV-02 요구 문서만 보내 시간 기록.

### 단계 F: 배포 실측과 문서 맞추기 (SC-105, SC-106, SC-108 / Q-101, Q-102)
`npm run lint`·`npm run build`·pytest 통과 뒤 묶음 병합으로 main에 올린다(**푸시·병합은 먼저 묻는다, 배포 2번 차감 예상**). 배포 주소에서 지시문 0.5.0 첫 요청(처음 성적서)과 두 번째 요청(저장 재사용), 요구만 읽기를 각각 두 번 잰다. Spec·Plan 상태, 1차 Spec Q-6, Intent 지난 작업, 정현(Q-101)·원준(사용법) Slack 공유.
**끝 확인:** SC-105·106 측정표, 문서 상태 "구현"으로. **결과(2026-11-25):** PR #21 병합, 배포 실측은 [docs/qa/2026-11-25-engine-speed-accuracy.md](qa/2026-11-25-engine-speed-accuracy.md). 목표 고침은 Spec 변경 이력.

## 4. 테스트 전략
기준선: 이번 작업 시작 시점 전체 pytest(main 266개 + 키 공백 수정 3개), `npm run lint`·`npm run build` 통과.

| SC | 확인 수단 | 어디에 | 자동/수작업 |
|---|---|---|---|
| SC-101 | 나누기 경계값 시험 | `test_batching.py` | 자동 |
| SC-102 | 가짜 AI 묶음 실패 | `test_batching.py`, `test_analyze_usecase.py` | 자동 |
| SC-103 | 가짜 AI 요구 20개 짝 | `test_analyze_usecase.py` | 자동 |
| SC-104 | 개발용 세트 2회×2사례, 정답 비교 | 단계 D 실행 기록(`docs/qa/`) | 수작업(AI 비용 4회) |
| SC-105 | 배포 주소 단계별 시간 2회 | 단계 F 측정표 | 수작업 |
| SC-106 | 배포 주소 요구만 읽기 2회 | 단계 F 측정표 | 수작업 |
| SC-107 | 따로 읽기 합침 = 한 번에 읽기, 기존 요청 | `test_api_analyze.py` | 자동 |
| SC-108 | 회귀 | 전체 pytest, lint, build, health, `test_judge_determinism.py` | 자동 |
| SC-109 | 가짜 AI 제공사 전환 중 섞임 | `test_analyze_usecase.py`, `test_ai_adapters.py` | 자동 |

- **먼저 실패해야 하는 시험:** 단계 A·B·C·E의 새 시험(구현 전 실행해 실패 확인).
- **AI 비용:** 실제 호출은 단계 B 측정, 단계 D(4회), 단계 F(배포 6회 안팎)에서만.

## 5. 제약과 주의점
| 단계 | 내용 |
|---|---|
| Always | 시험 먼저, 단계 끝 전체 pytest, 판정 규칙·출력 계약 그대로, 파일 300줄·함수 40줄, 정확도는 저장소 끄고 2회 모두 |
| Ask first | 커밋·푸시·PR·병합(배포 차감), 묶음 기준·동시 상한을 계획과 다르게 바꾸기, 기존 API 모양 변경, 저장소의 0.4.0 행 지우기, 모델·effort 변경 |
| Never | 키를 코드·로그·결과에 남기기, 일부 묶음만 성공한 결과를 돌려주기, 시험용 세트 보기, 정답을 엔진 규칙으로 만들기 |

- **비밀 키:** 바뀌는 것 없음. 키 공백 제거 수정(`fix/env-whitespace`)을 같은 묶음 병합에 넣는다.
- **속도·용량:** 나누면 호출 수가 늘어 입력 토큰(시험 항목 목록이 짝 맞추기 묶음마다 반복)이 는다. 비용은 단계 B·C에서 호출 수와 함께 기록한다. 계정 한도에는 한참 못 미친다.
- **위험:** 묶음으로 나누면 AI가 문서 전체 맥락(예: 머리말의 품목·전압 등급)을 못 본다. 정확도가 떨어지면 첫 묶음의 머리말 조각을 다른 묶음에 맥락으로 붙이는 방안을 검토한다(이때 Spec FR-103과 충돌하므로 먼저 묻는다).
- **지금 돌아가는 것 보호:** 기존 `/api/py/analyze/extract` 요청·응답 모양 그대로, 판정 결정성 시험 그대로.
- **되돌리기:** 단계마다 로컬 커밋이라 `git revert`로 한 단계씩. 나누기는 묶음 기준을 아주 크게 하면 1차와 같은 한 번 호출이 된다.
- **배포 횟수:** 확인용 푸시 없음. 단계 F에서 한 번에 묶음 병합.
