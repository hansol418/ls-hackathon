# Plan: 분석 결과 저장

| 항목 | 내용 |
|---|---|
| 상태 | **구현** (2026-11-25 승인, 같은 날 main 병합 PR #22·배포 확인) |
| 날짜 | 2026-11-25 |
| 입력 | [Spec-save-results.md](Spec-save-results.md), [Intent.md](Intent.md) |
| 참고 | [ERD.md](ERD.md), `supabase/migrations/0001~0005`, [Plan-engine-speed.md](Plan-engine-speed.md), `.claude/rules/code.md` |

**요약:** 화면이 `POST /api/py/cases/{case_id}/analyze`를 로그인 토큰과 함께 한 번 부르면, 서버가 주인을 확인하고 보관함에서 문서를 받아 지금 엔진(읽기 → 짝 → 판정 → 설명)을 이어 돌리며 단계마다 Supabase에 저장한다. 업무 순서(저장 순서·실패 정리·중복 거절)는 usecase에 두고 가짜 저장소로 시험하며, Supabase 호출은 표준 HTTP 어댑터 한 곳에 모은다.

## 1. 기술과 버전
2026-11-25 확인. **새 라이브러리 없음.**

| 항목 | 값 | 확인 |
|---|---|---|
| Python·FastAPI | 로컬 3.11.9, Vercel 3.12, fastapi 0.123.0 | pyproject, Vercel 로그 |
| Supabase 호출 | 표준 `urllib`(PostgREST `/rest/v1`, Auth `/auth/v1/user`, Storage `/storage/v1/object`) | 성적서 저장소 어댑터와 같은 방식(2026-11-25 결정) |
| 서버 키 | `SUPABASE_URL`, `SUPABASE_SECRET_KEY`(이미 .env·Vercel에 있음). 새 키는 `apikey` 머리글에만 | 2026-11-25 Supabase 문서 |
| 사용자 확인 | `GET /auth/v1/user`에 화면이 보낸 사용자 토큰(`Authorization: Bearer`) + `apikey` | [확인 필요: secret 키를 apikey로 써도 되는지 단계 C 첫 호출로 확인. 안 되면 publishable 키 환경변수 추가(Ask first)] |
| DB | 프로젝트 `firgmuwjahbxsstwgpne`, 마이그레이션 0001~0005 적용됨 | list_migrations |

## 2. 구조와 파일
### 파일 트리 (신규·변경만)
```
supabase/migrations/0006_documents_bucket_and_one_run.sql  신규. 보관함 documents(비공개)·본인 폴더 정책, 검토 건마다 진행 중·성공 실행 하나만(부분 유일 인덱스)
engine/usecases/case_ports.py      신규. 주인 확인·문서 받기·결과 저장 인터페이스와 경계 값(데이터 클래스), 오류 종류
engine/usecases/save_analysis.py   신규. 분석을 이어 돌리며 단계마다 저장, 실패 정리, 단계 기록(업무 순서)
engine/adapters/supabase_rest.py   신규. 표준 HTTP로 PostgREST·Auth·Storage 부르기(머리글, 오류 변환). 성적서 저장소도 이걸 쓰게 정리
engine/adapters/supabase_cases.py  신규. 토큰 → 사용자, 검토 건·문서 읽기, 보관함 파일 받기, 읽기 상태 갱신
engine/adapters/supabase_results.py 신규. 실행 기록·요구사항·시험 항목·짝·판정·설명 저장과 실패 정리(행 모양 변환)
engine/adapters/supabase_cache.py  변경. supabase_rest 사용(동작 그대로)
api/index.py                       변경. POST /api/py/cases/{case_id}/analyze, 새 오류 코드 처리
tests/test_save_analysis.py        신규. 가짜 저장소·가짜 AI로 순서·실패·중복·주인(SC-201~204)
tests/test_supabase_results.py     신규. 가짜 HTTP로 행 모양·요청 순서·키 위치
tests/test_supabase_cases.py       신규. 가짜 HTTP로 토큰 확인·문서 받기
tests/test_api_cases.py            신규. 새 경로의 상태 코드와 오류 모양
docs/engine-api.md                 변경. 화면 순서를 "분석 요청 한 번 + 저장된 표 읽기"로
docs/ERD.md                        변경. 보관함 결정, verdicts.evidence 내용(Q-1), 실행 하나 규칙, 저장 흐름
```
새 파일은 각각 200줄 안쪽을 목표로 한다.

### 의존 방향
`save_analysis.py`(usecases)는 `case_ports.py`의 인터페이스와 기존 usecase(`extract_all`, `match_items`, 판정, `explain_records`)만 안다. Supabase·HTTP·FastAPI 이름을 모른다(`test_architecture.py`). 어댑터가 인터페이스를 구현하고 `api/index.py`가 조립한다.

### 데이터
- **0006 마이그레이션(적용 전에 묻는다):**
  - `storage.buckets`에 `documents`(비공개). `storage.objects` 정책: 로그인 사용자가 `documents` 버킷의 첫 폴더가 자기 `auth.uid()`인 경로만 올리기·읽기·지우기. 경로 규칙 `{user_id}/{case_id}/{파일 이름}`을 `documents.storage_path`에 적는다.
  - `analysis_runs (case_id)` 부분 유일 인덱스(`status in ('running','succeeded')`): 동시에 온 두 요청 중 하나만 실행을 만든다(FR-208, 검사와 기록 사이 틈 없음). 실패한 실행은 몇 개든 남을 수 있다.
- **저장 모양:**
  | 테이블 | 엔진 값 → 열 |
  |---|---|
  | `analysis_runs` | status, rule_version, model_name(쓴 제공사 표시 이름), ai_provider, prompt_version, ai_switch_reason, step_log `[{step, status, count, seconds, error?}]`, started_at·finished_at |
  | `requirements` | origin `ai`, req_code(R-001…), document_id(요구 문서 행), category, text_original, source_location(문서 번호·절·판), conditions(계약 JSON) |
  | `test_items` | test_code(문서 시험 번호), document_id(그 시험 항목의 문서 행), result, text_original, source_location, conditions |
  | `matches` | run_id, 요구사항 행·시험 항목 행, confidence (AI가 짝이라고 본 것만, Q-2) |
  | `verdicts` | run_id, requirement 행, verdict, reasons, missing_conditions, bulk_exclude_reasons, evidence `{used_test_item_ids, notes}`(Q-1 추천안), 설명 단계 뒤 explanation·risk·supplementary_test |
- **실패 정리:** 이번 실행의 요구사항·시험 항목을 검토 건 단위로 지운다(짝·판정은 FK `on delete cascade`로 따라 지워짐). 첫 분석만 다루므로 확정 이력이 있을 수 없다(확정은 성공한 실행 뒤).

### 계약
| 요청 | 받는 것 | 돌려주는 것 |
|---|---|---|
| `POST /api/py/cases/{case_id}/analyze` | 머리글 `Authorization: Bearer <사용자 토큰>`, 본문 없음 | 200 `{run_id, status: "succeeded", counts: {requirements, test_items, verdicts}, ai}` |

| 상태 | `error.code` | 언제 |
|---|---|---|
| 401 | `AUTH_REQUIRED` | 토큰 없음·만료·위조 |
| 404 | `CASE_NOT_FOUND` | 검토 건이 없거나 요청자가 주인이 아님(남의 건 존재를 알리지 않음) |
| 409 | `ANALYSIS_EXISTS` | 진행 중이거나 성공한 실행이 있음(`where`에 상태) |
| 400 | `DOCUMENTS_INVALID` | 요구 문서가 0개·2개 이상, 보관함에 파일 없음 |
| 502 | `AI_FAILED` | AI 실패(정리 뒤 실행 기록은 failed) |
| 503 | `STORE_FAILED` | Supabase 저장·읽기 실패(정리 시도 뒤) |
| 500 | `AI_SETTINGS_MISSING`, `STORE_SETTINGS_MISSING` | 서버 환경변수 없음 |

- 기존 단계별 API(`/api/py/analyze/*`, `/api/py/judge`)는 그대로 둔다(저장 없이 쓰는 개발·채점용).
- 화면 순서(engine-api.md에 쓴다): 검토 건 만들기 → 보관함에 올리고 `documents` 행 추가(화면, RLS) → 분석 요청(오래 걸림, 기다림) → 그동안 1~2초마다 `analysis_runs`(step_log)·`requirements`·`verdicts` 읽기.

## 3. 단계별 접근
단계마다 전체 pytest, 로컬 커밋(속도 2차 때 허용받은 방식, 이번에도 묻고 따름).

### 단계 A: 0006 마이그레이션 (FR-208 DB 부분, FR-212 / SC-204 일부, SC-206) — **적용 전에 묻는다**
SQL 파일을 쓰고, 승인 뒤 적용한다. 되돌리는 트랜잭션 안에서 가짜 사용자 둘로 확인: 같은 검토 건에 running 실행 두 개 → 두 번째 막힘, failed 뒤 running 가능, A가 B 폴더 객체를 못 읽음. 보안 점검(get_advisors) 0건 유지.
**끝 확인:** 위 확인표, 보안 점검 결과.

### 단계 B: 업무 순서 (FR-201~209, 213 / SC-201~204)
시험 먼저(`test_save_analysis.py`): 저장 순서·단계 기록, 짝 맞추기 실패 시 정리·실패 기록, 주인 아님·토큰 없음이면 저장 0번, 이미 실행이 있으면 거절, 요구 문서 0·2개, 설명 실패는 성공 유지. 그다음 `case_ports.py`·`save_analysis.py`.
**끝 확인:** 시험 통과, 아키텍처 시험 통과.

### 단계 C: Supabase 어댑터 (FR-202~206, 210~211 / SC-209 일부)
시험 먼저(가짜 HTTP): 행 모양(위 표), 키는 apikey에만, 사용자 토큰은 Auth 호출에만, 오류 → `STORE_FAILED` 위치·원인·힌트. `supabase_rest.py`로 공통 HTTP를 모으고 성적서 저장소도 옮긴다(기존 시험 그대로 통과). 실제 Auth 호출 한 번으로 [확인 필요] 해소.
**끝 확인:** 시험 통과, 기존 `test_supabase_cache.py` 통과.

### 단계 D: API 경로 (FR-207·208·213 / SC-203·204 API 부분)
시험 먼저(`test_api_cases.py`, 가짜 의존성): 401·404·409·400·502·200 모양. 구현.
**끝 확인:** 시험 통과, `/api/py/health` 그대로.

### 단계 E: 실제 DB로 끝까지 (SC-205, SC-206) — **시험용 사용자 만들기 전에 묻는다**
로컬 서버 + 실제 Supabase. Auth 관리자 API로 시험용 사용자 둘을 만들고(이메일 확인 생략), A로 로그인 토큰을 받아 검토 건·문서 행 추가·보관함 업로드(C-DEV-02) → 분석 요청 → 표 확인(건수·판정 분포를 엔진 단독 결과와 비교), B 토큰으로 거절 확인. 끝나면 시험 사용자·검토 건·파일을 지운다. 키·토큰은 출력하지 않는다.
**끝 확인:** 확인표를 `docs/qa/`에 기록.

### 단계 F: 배포·문서·공유 (SC-207, SC-208 / Q-1~3)
lint·build·pytest 뒤 묶음 병합(**푸시·병합은 묻는다, 배포 2번 예상**). 배포 주소에서 단계 E를 한 번(시간 기록, 데이터 정리). ERD·engine-api.md 갱신, 상태 "구현", 원준에게 저장 모양·읽는 법 Slack.
**끝 확인:** 배포 실측표, 문서 상태.

## 4. 테스트 전략
기준선: 시작 시점 pytest 297개, lint·build 통과.

| SC | 확인 수단 | 어디에 | 자동/수작업 |
|---|---|---|---|
| SC-201 | 가짜 저장소·가짜 AI | `test_save_analysis.py` | 자동 |
| SC-202 | 가짜 AI 실패 주입 | `test_save_analysis.py` | 자동 |
| SC-203 | 가짜 인증 | `test_save_analysis.py`, `test_api_cases.py` | 자동 |
| SC-204 | 가짜 실행 상태 + 실제 DB 부분 유일 인덱스 | `test_save_analysis.py`, 단계 A 트랜잭션 확인 | 자동 + 수작업 |
| SC-205 | 실제 DB 끝까지 | 단계 E 기록 | 수작업 |
| SC-206 | 보관함 정책 | 단계 A·E 확인 | 수작업 |
| SC-207 | 배포 끝까지 | 단계 F 기록 | 수작업 |
| SC-208 | 회귀 | 전체 pytest, lint, build | 자동 |
| SC-209 | 키 패턴 검색, 가짜 HTTP 머리글 검사 | `test_supabase_results.py`, 단계 F 점검 | 자동 + 수작업 |

- **먼저 실패해야 하는 시험:** 단계 B·C·D의 새 시험.
- **AI 비용:** 단계 E(분석 1~2회), 단계 F(1회).

## 5. 제약과 주의점
| 단계 | 내용 |
|---|---|
| Always | 시험 먼저, 단계 끝 전체 pytest, 판정 규칙·지시문 그대로, 파일 300줄·함수 40줄, 시험 데이터는 쓰고 나서 지움 |
| Ask first | 0006 마이그레이션 적용, 시험용 Auth 사용자 만들기, 새 환경변수(publishable 키가 필요해지면), 푸시·PR·병합, ERD Q-1 방식이 바뀌는 경우 |
| Never | secret 키·사용자 토큰을 응답·로그·파일에 남기기, 남의 검토 건에 쓰기, 확정 이력(`confirmations`)을 서버가 쓰기, 실패한 실행의 반쪽 결과 남기기 |

- **비밀 키:** secret 키는 서버에서만, `apikey` 머리글에만. 사용자 토큰은 Auth 확인에만 쓰고 저장·로그 금지.
- **속도:** 저장 호출이 단계마다 몇 번(행 묶음 한 번에 insert) 늘어난다. 단계 E에서 저장에 쓴 시간을 따로 잰다. 추정값 없음.
- **원칙 점검:** 화면이 결과를 되돌려 보내는 방식보다 복잡하지만, AI 결과를 서버만 쓴다는 ERD 원칙을 지키는 가장 단순한 길이다. 진행 표시는 Realtime 없이 읽기 반복으로 단순하게 둔다.
- **지금 돌아가는 것 보호:** 기존 단계별 API와 성적서 저장소 동작 그대로(기존 시험).
- **되돌리기:** 코드는 단계별 로컬 커밋 `git revert`. 0006은 인덱스·정책·버킷 drop으로 되돌린다(파일 맨 위에 되돌리는 SQL 주석).
- **배포 횟수:** 단계 F 한 번의 묶음 병합(2번).
