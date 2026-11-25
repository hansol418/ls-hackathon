# Plan: 결과물 만들기

| 항목 | 내용 |
|---|---|
| 상태 | **구현** (2026-11-25, 로컬 실제 DB 확인 `docs/qa/2026-11-25-outputs.md`) |
| 입력 | [Spec-outputs.md](Spec-outputs.md) |

## 1. 기술
새 라이브러리 없음. Excel은 `openpyxl` 3.1.5(이미 의존성), Supabase는 기존 `SupabaseRest`(표준 HTTP).

## 2. 구조와 파일
```
engine/usecases/outputs.py          신규. 경계 값(스냅숏), 현재 판정·재사용 인정 계산, Compliance Matrix·DR 요약·보완 시험 계획 행 만들기(순수)
engine/usecases/output_ports.py     신규. OutputSource 인터페이스(검토 건 스냅숏 읽기), NoAnalysisYet 오류
engine/adapters/supabase_outputs.py 신규. 스냅숏 읽기(review_cases, requirements, test_items, 최근 성공 실행, verdicts, matches, confirmations)
engine/adapters/excel_outputs.py    신규. 결과물 → xlsx 바이트(시트 셋)
api/index.py                        변경. GET /api/py/cases/{case_id}/outputs(JSON), GET /api/py/cases/{case_id}/outputs.xlsx
tests/test_outputs.py               신규. 현재 판정·재사용 인정·묶기(SC-301~303)
tests/test_excel_outputs.py         신규. 시트·머리글·행(SC-304)
tests/test_api_outputs.py           신규. 상태 코드(SC-305)
docs/engine-api.md                  변경. 결과물 요청 추가
```
주인 확인은 `SupabaseCaseAccess.user_of`·`case_for`를 그대로 쓴다.

## 3. 단계
- **A** 업무 규칙(`outputs.py`) — 시험 먼저(SC-301~303)
- **B** Excel(`excel_outputs.py`) — 시험 먼저(SC-304)
- **C** Supabase 읽기 + API — 가짜 HTTP·가짜 의존성 시험 먼저(SC-305)
- **D** 실제 DB 끝까지(SC-306), 기록, 사용법 문서, 묶음 병합

## 4. 테스트 전략
| SC | 수단 |
|---|---|
| SC-301~303 | `test_outputs.py` |
| SC-304 | `test_excel_outputs.py`(파일을 다시 열어 확인) |
| SC-305 | `test_api_outputs.py`, `test_supabase_outputs.py` |
| SC-306 | 단계 D 스크립트 기록(`docs/qa/`) |
| SC-307 | 전체 pytest, lint, build |

## 5. 제약
Always: 시험 먼저, 파일 300줄·함수 40줄, 커밋·작업 브랜치 푸시 자주. Never: AI 호출, 남의 검토 건 읽기, 키 출력. 되돌리기: 새 경로만 추가하므로 커밋 revert.
