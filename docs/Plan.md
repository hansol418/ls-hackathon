# Plan: 대조 엔진 1차

| 항목 | 내용 |
|---|---|
| 상태 | **승인** (2026-11-25 한솔) |
| 날짜 | 2026-11-25 |
| 입력 | [Spec.md](Spec.md), [Intent.md](Intent.md) |
| 참고 | [IA.md](IA.md) 4장, [판정결과-모양.md](판정결과-모양.md), [ERD.md](ERD.md), [GLOSSARY.md](../GLOSSARY.md), [ADR 0001](adr/0001-stack-nextjs-python-supabase.md), `.claude/rules/code.md` |

**요약:** 문서를 읽어 요구사항·시험 항목·조건을 뽑고(AI), 짝짓고(AI), 규칙으로 판정해 계약 JSON을 돌려주는 엔진을 만든다. 판정 규칙을 먼저 AI 없이 시험으로 굳히고, 그 바깥에 문서 읽기와 Claude 호출을 어댑터로 붙인다.

## 1. 기술과 버전
확인한 날: 2026-11-25. 명령: `.venv/Scripts/python -m pip list`, `pyproject.toml`·`requirements*.txt`(feat/app-skeleton 브랜치).

| 칸 | 값 |
|---|---|
| 언어 | Python 3.11(로컬 `.venv`, 정확한 패치 버전 [확인 필요]). Vercel 빌드는 3.12였다(PR #8 프리뷰 로그) |
| 쓰는 라이브러리(설치됨) | fastapi 0.123.0(엔진 API), pydantic 2.14.4(fastapi가 함께 설치, 요청·응답 모양 검사) |
| 시험 도구(설치됨) | pytest 8.4.2, httpx 0.28.1(API 시험), uvicorn 0.38.0(로컬 엔진 서버) |
| 저장소 | 없음(1차는 DB에 쓰지 않는다. ERD 변경 없음) |
| 실행 환경 | Windows 11 로컬: `.venv/Scripts/python -m uvicorn api.index:app --port 8000` + `npm run dev`. 배포는 Vercel Python 함수 |
| 프로젝트 형태 | 웹 API(Vercel 함수) + 채점 CLI |
| 성능 목표 | 정하지 않음. 분석 한 번의 단계별 시간을 측정해 기록한다(Q-6) |
| **새로 들이는 것** | **Ask first**(5장). 설치함(한솔 승인 2026-11-25): `anthropic==2.14.0`(Claude 호출), `google-genai==3.6.1`(Claude 키 문제 때 대체로 Gemini 호출). 정현과 데이터 형식 합의 뒤 결정: `openpyxl`(Excel 읽기), `python-docx`(Word 읽기), `pypdf`(텍스트 PDF 읽기) |

## 2. 구조와 파일
### 파일 트리 (신규·변경만)
```
engine/                          신규. 엔진 패키지(api/와 eval/이 함께 쓴다)
  domain/                        업무 규칙. 바깥 이름(파일, 네트워크, fastapi, anthropic)을 모른다
    codes.py                     신규. 판정·이유·제외 이유 코드 값(판정결과-모양 2절)
    models.py                    신규. Condition, Requirement, TestItem, Match, Verdict 등 데이터 클래스
    units.py                     신규. 조건 키별 기준 단위와 환산(Spec 부록 A)
    coverage.py                  신규. 요구 조건 하나 ↔ 시험 조건들의 덮임 비교(빠진 범위·항목 계산)
    judge.py                     신규. 판정 순서(FR-020~037)와 이유 모으기
    bulk.py                      신규. 일괄 확정 제외 이유(FR-040)
    explanation_guard.py         신규. 설명에 없는 조건이 들어갔는지 검사(FR-043)
  usecases/
    ports.py                     신규. 바깥이 구현할 인터페이스: DocumentReader, Extractor, Matcher, Explainer
    analyze.py                   신규. 읽기 → 뽑기 → 짝짓기 → 판정 → 설명을 단계별로 부르는 조립
  adapters/
    readers.py                   신규. xlsx·docx·pdf → 원문 조각(위치 포함). 형식 판별과 읽지 못함 처리
    claude_ai.py                 신규. Extractor·Matcher·Explainer의 Claude 구현(키는 환경변수)
    contract_json.py             신규. 도메인 결과 ↔ 판정결과-모양 JSON
api/index.py                     변경. /api/py/judge, /api/py/analyze 추가
eval/score.py                    신규. 채점 CLI(정답 JSON + 엔진 결과 JSON → 층별 점수표)
eval/metrics.py                  신규. 지표 계산과 Wilson 구간
tests/
  test_units.py                  신규. 환산과 환산 불가
  test_coverage.py               신규. 범위·경계·목록 조건 덮임
  test_judge_rules.py            신규. FR-020~037 사례(라벨링 S1~S8 포함)
  test_judge_determinism.py      신규. 같은 입력 같은 결과(SC-002)
  test_bulk_and_guard.py         신규. 제외 이유, 설명 걸러내기
  test_readers.py                신규. 작은 파일을 시험 안에서 만들어 읽기·오류 확인
  test_analyze_usecase.py        신규. 가짜 Extractor·Matcher·Explainer로 전체 흐름
  test_api_analyze.py            신규. API 모양·오류 응답
  test_metrics.py                신규. 지표 계산(손으로 계산한 값과 비교)
  test_architecture.py           신규. engine/domain이 바깥 모듈을 import하지 않는지
  fixtures/dev/ev-relay/         신규. 개발용 세트: 정현 EV 릴레이 입력·정답을 계약 JSON으로 옮긴 것
pyproject.toml, requirements.txt 변경. 승인된 라이브러리 추가(두 파일을 같게, 기존 시험이 검사)
```

### 의존 방향
`api/`, `eval/` → `engine/usecases` → `engine/domain`. `engine/adapters` → `engine/usecases/ports`·`engine/domain`. **domain은 아무것도 import하지 않는다**(표준 라이브러리만). `test_architecture.py`가 이를 검사한다. 같은 층끼리는 부르지 않고 `usecases/analyze.py`나 `api/index.py`에서 조립한다.

### 데이터
DB 변경 없음. ERD.md의 `requirements`·`test_items`·`matches`·`verdicts`와 같은 모양을 JSON으로만 돌려준다(저장은 다음 조각).

### 계약
- `POST /api/py/judge`: 본문 = ①·② JSON(요구사항·시험 항목·짝). 응답 = ③ 판정 목록. AI 없음, 결정적.
- `POST /api/py/analyze`: multipart = `case_kind`(`same_project`/`carry_over`), `requirement_file`, `test_files`(1개 이상), `stage`(`all` 기본, `extract`/`match`/`judge`로 나눠 부를 수 있음, NFR-003). 응답 = 판정결과-모양 1~5절 JSON + `rule_version` + `document_errors`.
- 오류 응답: `{ "error": { "code", "where", "cause", "hint" } }`. 코드: `READ_UNREADABLE`, `READ_UNSUPPORTED`, `READ_CORRUPT`, `INPUT_MISSING`, `AI_FAILED`, `AI_TIMEOUT`, `AI_KEY_MISSING`.
- 채점 CLI: `.venv/Scripts/python -m eval.score --answers <정답.json> --results <엔진결과.json> [--runs N]` → 표준 출력에 지표표(값, 분자/분모, Wilson 95%).
- 출력 키 이름은 판정결과-모양.md와 같다. 짝 지표 키는 `match_at_1`, `match_at_3`(Q-4).

### 구조 결정
판정은 규칙이 하고 AI는 읽기·짝짓기·설명만 한다는 팀 결정(문제정의)을 코드 경계로 옮겼다. 규칙(domain)을 AI 없이 시험할 수 있어야 정답셋으로 틀린 층을 가려낼 수 있고, 정현의 채점 코드가 같은 규칙을 불러 쓸 수 있다(ADR 0001). AI 제공사는 `ports.py` 인터페이스 뒤에 두어 바꿀 수 있게 한다.

## 3. 단계별 접근
작업 브랜치: PR #8(뼈대 앱)이 main에 들어간 뒤 `feat/engine-v1`에서 한다. 그 전에는 `feat/app-skeleton` 위에서 로컬로만 한다. **단계가 끝날 때마다 로컬 커밋, 푸시는 1차 전체가 끝났을 때 한 번**(배포 1번 차감).

### 단계 A: 규칙 판정 (FR-020~037, FR-025·026, NFR-002 / SC-001, SC-002)
- 하는 일: `codes.py`·`models.py`·`units.py` → **실패하는 시험 먼저**(`test_units`, `test_coverage`, `test_judge_rules`, `test_judge_determinism`, `test_architecture`) → `coverage.py`·`judge.py` 구현.
- 시험 사례: EV 릴레이 정답 11개(조건을 손으로 넣은 입력), 라벨링 S1~S8, 경계값(경계 포함/미포함, 한쪽 끝만 있는 범위, 빈 조건, 중복 짝, 불합격만, 결과 없음).
- **끝 확인:** `.venv/Scripts/python -m pytest tests/test_units.py tests/test_coverage.py tests/test_judge_rules.py tests/test_judge_determinism.py tests/test_architecture.py` 모두 통과.
- 시연: 가능(조건이 뽑힌 JSON → 판정).

### 단계 B: 일괄 확정 제외·설명 걸러내기 (FR-040, FR-043 / SC-005, SC-007)
- 하는 일: 시험 먼저 → `bulk.py`, `explanation_guard.py`.
- **끝 확인:** `tests/test_bulk_and_guard.py` 통과.
- 시연: 가능(A에 의존).

### 단계 C: 채점 명령 (FR-053, FR-054 / SC-004 일부)
- 하는 일: EV 릴레이 정답을 `tests/fixtures/dev/ev-relay/answers.json`으로 옮긴다(정답셋-모양 v0.1 모양, [확인 필요: Q-5 정현과 파일 모양 맞추기]). 시험 먼저(`test_metrics`, 손으로 계산한 기대값) → `eval/metrics.py`, `eval/score.py`.
- **끝 확인:** 단계 A 결과(조건을 손으로 넣은 입력)로 `python -m eval.score ...`를 돌리면 지표표가 나온다.
- 시연: 가능. 이 시점에 "규칙만의 점수"를 먼저 기록한다(AI 없는 상한선).

### 단계 D: 문서 읽기 (FR-001·002 위치, FR-004~006 / SC-006) — **결정 대기: 라이브러리 3개 승인**
- 하는 일: 승인 뒤 `openpyxl`·`python-docx`·`pypdf` 설치·고정 → 시험 먼저(시험 안에서 작은 xlsx·docx·pdf를 만들어 읽기, 글자 없는 PDF, .hwp, 손상 파일) → `readers.py`.
- **끝 확인:** `tests/test_readers.py` 통과, 기존 `test_dependency_files` 통과.
- 시연: 가능(파일 → 위치가 붙은 원문 조각).

### 단계 E: Claude로 뽑기·짝짓기·설명 (FR-002·003·007·010~013·041·042·052) — **결정 대기: `anthropic` 승인, 모델 선택**
- 하는 일: `ports.py` → 가짜 구현으로 `test_analyze_usecase` 먼저 → `analyze.py` → `claude_ai.py`(구조화된 JSON 출력, 원문 인용은 원문에서 그대로 자르는지 코드가 검사). 모델과 호출 방식은 `claude-api` 스킬 문서를 확인해 정한다(후보: Claude Sonnet 5.5).
- **끝 확인:** 가짜 구현 시험 통과. 실제 키로 로컬에서 EV 릴레이 입력을 한 번 돌려 결과 JSON을 저장(키는 `.env`, 커밋 안 함).
- 시연: 가능(파일 → 판정, 로컬).

### 단계 F: API 연결 (FR-050·051, NFR-001·003 / SC-003, SC-008, SC-009)
- 하는 일: 시험 먼저(`test_api_analyze`: 모양, `stage` 나눠 부르기, 오류 코드) → `api/index.py`에 두 경로 추가.
- **끝 확인:** uvicorn으로 띄워 `/api/py/analyze`에 EV 릴레이 입력을 보내면 11개 판정 JSON, `/api/py/health` 200. `npm run lint`·`npm run build`·전체 pytest 통과. 저장소 키 패턴 검색 0건.
- 시연: 가능.

### 단계 G: 개발용 세트 점수 기록과 문서 맞추기 (SC-004, SC-010)
- 하는 일: 단계 E 결과로 채점, 같은 세트 N번 돌려 범위 기록. `running-qa`로 QA 시트(`docs/qa/`)와 HITL 목록. Spec·Plan 상태, 판정결과-모양(조건 키 부록 A 흡수), Intent 지난 작업, 정현에게 추가 조건 키(⊕) 알림.
- **끝 확인:** QA 시트에 SC-001~010이 Pass / Fail / No Run으로 적혀 있다((나)용 샘플이 없으면 SC-010은 No Run).
- 시연: 1차 전체.

## 4. 테스트 전략
기준선: 지금 시험 3개(`test_api_health.py` 2개: 상태 200·없는 경로 404, `test_dependency_files.py` 1개)가 통과한다(PR #8, 2026-11-25 실행 확인). 전체 명령: `.venv/Scripts/python -m pytest`.

| SC | 확인 수단 | 어디에 | 자동/수작업 |
|---|---|---|---|
| SC-001 | 함수 시험(규칙 사례표) | `test_judge_rules.py`, `test_coverage.py`, `test_units.py` | 자동 |
| SC-002 | 같은 입력 두 번 비교 | `test_judge_determinism.py` | 자동 |
| SC-003 | 로컬 API에 EV 릴레이 입력 + 계약 모양 검사 | 단계 F 수작업 기록 + `test_api_analyze.py`(가짜 AI) | 수작업 + 자동 |
| SC-004 | 채점 CLI 실행 | `test_metrics.py` + 단계 C·G 실행 기록 | 자동 + 수작업 |
| SC-005 | 가짜 설명 주입 | `test_bulk_and_guard.py` | 자동 |
| SC-006 | 오류 파일 주입 | `test_readers.py`, `test_api_analyze.py` | 자동 |
| SC-007 | 확신도 0.7 사례, 두 행 합침 사례 | `test_bulk_and_guard.py` | 자동 |
| SC-008 | 회귀 | 전체 pytest, `npm run lint`, `npm run build` | 자동 |
| SC-009 | 키 패턴 검색, `git ls-files .env` | 단계 F 점검표 | 수작업 |
| SC-010 | (나)용 샘플 실행 | 단계 G, 샘플 도착 전 No Run | 수작업 |

- **먼저 실패해야 하는 시험:** 단계 A·B·C·D·F의 시험 파일 전부(구현 전 실행해 실패를 확인하고 기록).
- **시험 데이터:** 정현 EV 릴레이 개발용 샘플(PR #13)을 `tests/fixtures/dev/`에 옮긴다. 시험용 세트는 두지 않는다(NFR-004). AI는 가짜 구현으로 대신하고, 실제 호출은 단계 E·F 수작업 확인에서만 한다.
- **판정 로직을 고칠 때:** 틀린 사례를 먼저 `tests/fixtures/dev/`(팀 규칙상 `eval/` 정답 샘플)에 추가하고 통과할 때까지 고친다(CLAUDE.md).

## 5. 제약과 주의점
| 단계 | 내용 |
|---|---|
| Always | 시험 먼저, 단계 끝에 전체 pytest 통과 확인, 용어집 말 사용, 판정결과-모양 계약과 같은 키, 파일 300줄·함수 40줄 상한 |
| Ask first | 남은 새 라이브러리(`openpyxl`, `python-docx`, `pypdf`), AI 모델 변경, 공개 계약(JSON 키·오류 코드) 변경, Vercel 환경변수 등록, 푸시·PR |
| Never | AI 키를 코드·로그·결과·커밋에 남기기, 시험용 세트를 엔진 담당 환경에 두기, 정답 라벨을 엔진 규칙으로 만들기, 효성 원본 자료 사용 |

- **새 라이브러리 이유와 대안:** `openpyxl`(DVP&R Excel, 대안: 없음에 가깝다. CSV로 받게 하면 현업 양식과 멀어진다), `python-docx`(Word 요구 문서, 대안: Word를 PDF로 바꿔 받기), `pypdf`(텍스트 PDF, 대안: `pdfplumber`는 표에 강하지만 더 무겁다), `anthropic`(Claude 공식 SDK, 대안: 이미 있는 httpx로 API 직접 호출. 재시도·형식 검사를 직접 짜야 한다).
- **AI 제공사 전환:** Claude 키 문제(401·402·403·자격 증명 없음)일 때만 Gemini로 넘어가고, 한 분석 안에서는 돌아가지 않는다. 쓴 제공사를 결과에 남긴다(ADR 0001).
- **비밀 키:** `ANTHROPIC_API_KEY`·`GEMINI_API_KEY`는 로컬 `.env`(git 무시, 이름만 `.env.example`)와 Vercel 서버 환경변수에만 둔다. 키가 없으면 `AI_KEY_MISSING` 오류로 알린다. 로그에는 키·문서 원문을 남기지 않는다.
- **속도·용량·비용:** 근거 있는 값 없음. 단계별 시간과 호출당 토큰을 측정해 기록한다. Python 함수 묶음 500 MB 이하(ADR 0001)는 단계 F에서 설치 크기를 보고 확인한다.
- **지금 돌아가는 것 보호:** `/api/py/health` 시험, `test_dependency_files`(pyproject와 requirements를 같게), lint·build를 단계마다 돌린다. 판정 결과는 `rule_version`이 같으면 같아야 한다.
- **되돌리기:** 단계마다 로컬 커밋이라 `git revert`로 한 단계씩 되돌린다. API 경로 추가는 기존 경로를 바꾸지 않는다.
- **원칙 점검:** 판정 기준표를 쓰지 않는 1차 결정은 라벨링 지침서 S9와 어긋난다(Spec Q-1). 더 단순한 대안은 없고, 정현과 채점 집계 방식을 맞추는 것으로 다룬다.
- **배포 횟수:** 확인용 푸시를 하지 않는다. 1차가 끝나면 한 번 푸시(1번 차감)하고, 병합은 다음 묶음에 넣는다.
