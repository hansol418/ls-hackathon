# 엔진 API 사용법 (화면용)

> 대상: 화면 담당(원준). 근거: [Spec-engine-speed.md](Spec-engine-speed.md) FR-110~112, [Spec.md](Spec.md)(엔진 1차, 출력 모양). 2026-11-25 기준.

## 한 줄 요약
요구 문서와 시험 문서를 **따로, 동시에** 보내고, 요구사항 목록이 오면 바로 띄운다. 둘 다 오면 짝 맞추기 → 판정 → 설명 순서로 부르고, 판정이 오면 표를 채우고 설명은 나중에 붙인다.

## 순서
| 순서 | 요청 | 보내는 것 | 받는 것 | 화면에서 할 일 | 로컬 실측(C-DEV-02·03) |
|---|---|---|---|---|---|
| 1a | `POST /api/py/analyze/extract/requirements` | `case_kind`, `requirement_document` | `requirements`, `document_errors`, `ai` | 요구사항 표(REV-02a)를 "판정 중"으로 먼저 띄운다 | 7~8초 |
| 1b | `POST /api/py/analyze/extract/tests` (1a와 **동시에**) | `case_kind`, `test_documents`(1개 이상) | `test_items`, `document_errors`, `ai` | 기존 시험 결과 요약(REV-02b) | 처음 성적서 12~15초, 저장된 성적서 0.5초 |
| 2 | `POST /api/py/analyze/match` | `case_kind`, `requirements`, `test_items`(1a·1b 응답 그대로) | `matches`, `ai` | "짝 맞추는 중" | 약 6~7초 |
| 3 | `POST /api/py/judge` | 2의 본문 + `matches` | `verdicts`, `rule_version` | 판정·이유·빠진 조건을 표에 채운다(AI 없음, 1초 미만) | 판정까지 처음 성적서 20~22초, 저장된 성적서 14~15초 |
| 4 | `POST /api/py/analyze/explain` | 3과 같은 본문 | `explanations`(요구사항별 설명·위험·보완 시험) | 근거 패널(REV-02c-S1)에 설명을 붙인다 | 판정 뒤 6~9초 |

- 한 번에 읽는 기존 요청 `POST /api/py/analyze/extract`(두 문서를 함께)도 그대로 된다. 다만 처음 성적서일 때 요구사항 목록도 시험 문서를 기다려야 한다.
- 2~4는 서버가 판정을 다시 계산하므로, 화면은 1a·1b 응답의 `requirements`·`test_items`를 고치지 말고 그대로 넘긴다.

## 파일 보내는 모양
```json
{
  "case_kind": "same_project",
  "requirement_document": {
    "document_id": "HVR-C-2026",
    "filename": "HVR-C-2026 Rev.A.docx",
    "version": "Rev.A",
    "content_base64": "<파일 바이트를 base64로>"
  }
}
```
- `case_kind`: `same_project`(같은 프로젝트) 또는 `carry_over`(기존 결과 재사용).
- 형식: Word(.docx), Excel(.xlsx), 텍스트 PDF. 스캔 PDF·.hwp는 `document_errors`로 이유와 함께 돌아온다(요청은 성공).
- 크기: Vercel 요청 상한 4.5 MB. base64로 1/3 늘어나므로 **파일 합계 약 3.3 MB까지**.

## 오류
| 상태 | `error.code` | 뜻 | 화면 |
|---|---|---|---|
| 400 | `INPUT_INVALID` | 요청 모양이 틀림(시험 문서 0개, base64 아님 등). `where`가 어느 칸인지 알려 줌 | 입력 다시 확인 안내 |
| 502 | `AI_FAILED` | AI 호출 실패. `where`가 단계(`extract`, `match`) | "다시 분석" 버튼 |
| 500 | `AI_SETTINGS_MISSING` | 서버 AI 설정 없음 | 관리자에게 알림 |

모든 오류는 `{"error": {"code", "where", "cause", "hint"}}` 모양이다. `hint`를 그대로 보여 줘도 된다.

## 주의
- 판정은 규칙이 낸다. 같은 요구사항·시험 항목·짝이면 판정은 항상 같다.
- `ai.providers_used`에 쓴 AI가 적힌다. Claude 키 문제일 때만 Gemini로 바뀌고, 한 단계 안에서는 섞이지 않는다.
- 요청 하나는 Vercel 함수 300초 안에서 끝난다. 화면은 요청마다 진행 표시를 따로 두면 된다.
