# ERD: 요구↔시험 대조 도구
> 상태: **설계안(PRD 전 초안)** · 작성 이한솔 + Claude(2026-11-25) · 용어는 [GLOSSARY.md](../GLOSSARY.md)를 따른다
> DB: Supabase(Postgres). PRD가 아직 없어 F번호 대신 [문제정의.md](문제정의.md)의 결과물·판정 원칙과 [판정결과-모양.md](판정결과-모양.md)를 근거로 쓴다. PRD가 나오면 F번호로 바꾼다.

## 1. ER 다이어그램
```mermaid
erDiagram
    profiles ||--o{ review_cases : "owns"
    review_cases ||--o{ documents : "has"
    review_cases ||--o{ analysis_runs : "is analyzed by"
    documents ||--o{ requirements : "yields"
    documents ||--o{ test_items : "yields"
    requirements ||--o{ matches : "paired in"
    test_items ||--o{ matches : "paired in"
    analysis_runs ||--o{ matches : "produces"
    analysis_runs ||--o{ verdicts : "produces"
    requirements ||--o{ verdicts : "judged by"
    requirements ||--o{ confirmations : "confirmed by"
    profiles ||--o{ confirmations : "writes"

    profiles {
        uuid id PK "auth.users.id"
        text display_name
        text role "researcher or admin"
        timestamptz created_at
    }
    review_cases {
        uuid id PK
        uuid owner_id FK
        text title
        text kind "same_project or carry_over"
        text customer_name
        text base_product_name "carry_over only"
        timestamptz created_at
    }
    documents {
        uuid id PK
        uuid case_id FK
        text side "requirement or test"
        text file_name
        text storage_path
        text version_label
        text language
        text content_hash
        text parse_status
        timestamptz created_at
    }
    requirements {
        uuid id PK
        uuid case_id FK
        uuid document_id FK
        text req_code "R-5"
        text category
        text text_original
        jsonb source_location
        jsonb conditions
    }
    test_items {
        uuid id PK
        uuid case_id FK
        uuid document_id FK
        text test_code "T-12"
        text text_original
        text result "pass fail not_recorded"
        jsonb source_location
        jsonb conditions
    }
    analysis_runs {
        uuid id PK
        uuid case_id FK
        text status
        text rule_version
        text model_name
        jsonb step_log
        timestamptz started_at
        timestamptz finished_at
    }
    matches {
        uuid id PK
        uuid run_id FK
        uuid requirement_id FK
        uuid test_item_id FK
        float confidence
    }
    verdicts {
        uuid id PK
        uuid run_id FK
        uuid requirement_id FK
        text verdict
        jsonb reasons
        jsonb missing_conditions
        jsonb evidence
        text explanation
        text risk
        jsonb supplementary_test
    }
    confirmations {
        uuid id PK
        uuid requirement_id FK
        uuid verdict_id FK
        uuid confirmed_by FK
        text confirmed_verdict
        text reuse_acceptance
        text confirm_mode "single or bulk"
        text note
        timestamptz confirmed_at
    }
```

## 2. 개체 설명
| 테이블 | 의미(용어집) | 근거 | 변경 가능한가 |
|---|---|---|---|
| profiles | 사용자(연구원, 관리자) | 의논 기록 11·17번(로그인) | 이름만 본인이 수정 |
| review_cases | 검토 건 | 문제정의 뼈대 (가)·(나) | 제목만 수정 |
| documents | 요구 문서 / 시험 문서(기존 시험 결과 포함) | 문제정의 결과물, adoption A1·A3 | 아니요. 새 버전은 새 행 |
| requirements | 요구사항과 조건(① 조건 뽑기) | 판정결과-모양 3절 | 아니요. 분석이 다시 만들면 새 행(아래 8절) |
| test_items | 시험 항목과 조건(① 조건 뽑기) | 판정결과-모양 3절 | 아니요 |
| analysis_runs | 분석 실행 한 번(규칙 버전, 단계 기록) | 같은 입력 같은 결과, 흐름 화면(how-we-build 7장) | 서버만 상태를 갱신 |
| matches | 요구사항 ↔ 시험 항목 짝(② 짝짓기) | 판정결과-모양 4절 | 아니요 |
| verdicts | AI·규칙이 낸 판정 원본(③ 판정·이유) | 판정결과-모양 5절, "AI 원본은 지우지 않는다" | 아니요 |
| confirmations | 확정 이력(연구원의 확정 판정, 재사용 인정) | 문제정의 판정 원칙, adoption D1·D3 | 아니요. 추가만 한다 |

## 3. 키와 관계
- 모든 기본 키는 `uuid`(`gen_random_uuid()`). 사람이 읽는 번호(`req_code`, `test_code`)는 검토 건 안에서만 유일하다.
- `review_cases.owner_id → profiles.id`: **RESTRICT**. 사용자를 지우기 전에 검토 건 처리를 먼저 정한다(확정 이력 보존).
- `documents`, `requirements`, `test_items`, `analysis_runs` → `review_cases`: **CASCADE**. 검토 건을 지우면 그 안의 자료도 지운다. 단, 아래 확정 이력 규칙 때문에 확정 이력이 있는 검토 건은 앱에서 삭제를 막는다.
- `matches`, `verdicts` → `analysis_runs`: **CASCADE**. 실행 기록과 함께 산다.
- `confirmations` → `requirements`, `verdicts`, `profiles`: **RESTRICT**. 확정 이력은 감사 근거라 따라 지워지면 안 된다.

## 4. 값 규칙
- 정해진 값은 enum 대신 **text + CHECK**로 둔다(값이 늘면 한 줄 마이그레이션). 코드 값은 [판정결과-모양.md](판정결과-모양.md) 2절과 같다.
  - `review_cases.kind IN ('same_project','carry_over')`, `carry_over`일 때만 `base_product_name` NOT NULL
  - `documents.side IN ('requirement','test')`, `parse_status IN ('pending','parsed','failed')`
  - `requirements.category IN ('electrical','performance','durability_env','mechanical','certification')`
  - `test_items.result IN ('pass','fail','not_recorded')`
  - `verdicts.verdict`, `confirmations.confirmed_verdict IN ('satisfied','partial','missing','needs_review')`
  - `confirmations.reuse_acceptance IN ('accepted','rejected','negotiating','not_entered')` 기본값 `not_entered`
  - `confirmations.confirm_mode IN ('single','bulk')`
  - `matches.confidence BETWEEN 0 AND 1`
- 유일 제약
  - `documents (case_id, content_hash)`: 같은 문서를 두 번 올려도 중복되지 않는다(how-we-build 경계값 검사표)
  - `requirements (case_id, req_code)`, `test_items (case_id, test_code)`
  - `verdicts (run_id, requirement_id)`: 한 실행에서 요구사항마다 판정은 하나
- 인덱스: 모든 외래 키, `confirmations (requirement_id, confirmed_at DESC)`(최신 확정 조회)

## 5. 접근 규칙 (RLS)
원칙: **사용자는 자기 검토 건만** 보고 고친다(의논 기록 17번). 판정은 서버(엔진)만 쓰고, 연구원은 확정 이력만 쓴다. 챗봇은 판정을 바꾸지 못한다(how-we-build 9장).

| 테이블 | 읽기 | 쓰기 | 수정 | 삭제 |
|---|---|---|---|---|
| profiles | 본인 | 가입 시 본인 | 본인(이름만) | 없음 |
| review_cases | owner | owner | owner(제목만) | owner, 확정 이력 없을 때만 |
| documents | 검토 건 owner | 검토 건 owner | 없음 | 검토 건 owner |
| requirements, test_items, analysis_runs, matches, verdicts | 검토 건 owner | **서버만**(service role) | 서버만 | 서버만 |
| confirmations | 검토 건 owner | 검토 건 owner, `confirmed_by = auth.uid()` | **없음** | **없음** |

- "검토 건 owner" 검사는 `exists (select 1 from review_cases c where c.id = <case_id> and c.owner_id = auth.uid())`로 쓴다.
- 관리자 역할의 권한은 IA·PRD에서 정한다(의논 기록 보류 항목). 그전에는 관리자도 일반 사용자와 같다.
- 뷰를 만들면 `security_invoker = true`로 둔다.
- 서비스 키는 서버 환경변수에만 둔다(how-we-build 8장).

## 6. 로컬 데이터와의 대응
| 로컬 | 테이블 | 메모 |
|---|---|---|
| `sim/` 합성 문서 세트(요구 문서, DVP&R) | documents(+ Storage 파일) | 시연할 때 올리는 입력 |
| `eval/` 개발용 정답셋 | DB에 넣지 않음 | 채점 코드가 파일로 읽어 엔진 출력(verdicts)과 비교 |
| 시험용 정답셋 | DB에 넣지 않음 | 정현이 따로 보관. 엔진 담당이 보지 않는다 |

## 7. 마이그레이션 계획 (적용은 승인 후)
| 순서 | 파일 | 내용 | 되돌리기 |
|---|---|---|---|
| 1 | `supabase/migrations/0001_profiles_cases_documents.sql` | profiles, review_cases, documents + RLS | 세 테이블 drop |
| 2 | `supabase/migrations/0002_extraction.sql` | requirements, test_items, analysis_runs + RLS | 세 테이블 drop |
| 3 | `supabase/migrations/0003_judgement.sql` | matches, verdicts, confirmations + RLS, 인덱스 | 세 테이블 drop |

- 로컬 Supabase나 브랜치 DB에서 먼저 돌려 보고, 실제 프로젝트 적용은 따로 묻는다.

## 8. 설계 메모와 한계
- **조건을 `jsonb`로 둔 이유:** 조건 키가 부품·규격마다 달라 열로 고정하기 어렵다. 규칙 엔진은 파이썬에서 JSON을 읽어 비교하고, DB에서 조건으로 검색할 일은 적다. 대안은 `conditions` 테이블(요구사항·시험 항목 공용)이며, 조건 검색이 필요해지면 바꾼다.
- **`reasons`, `evidence`, `supplementary_test`를 `jsonb`로 둔 이유:** 판정 하나에 딸린 묶음이라 따로 조회할 일이 없다. 이유 코드별 집계가 필요하면 그때 뷰로 푼다.
- **분석을 다시 돌리면:** 새 `analysis_runs` 행을 만들고 matches·verdicts를 새로 쓴다. 이전 실행은 지우지 않아 "고치기 전과 후"를 비교할 수 있다. 요구사항·시험 항목을 다시 뽑는 경우의 ID 유지 방법은 열린 질문이다.
- **`step_log`(jsonb):** 흐름 화면(후보)을 위해 단계별 상태·건수·시간·오류를 남긴다. 흐름 화면이 채택되면 `run_steps` 테이블로 뺀다.
- 용량(추정): 검토 건당 요구사항 30~40개, 시험 항목 25~35개(정현 추정 기준). 해커톤 규모에서는 성능 걱정이 없다.
- 이번 초안에 넣지 않은 것: 제품 사양 DB(확장), 챗봇 질문·답 기록과 문서 조각(챗봇 설계 때), 조치 담당 부서(PRD에서 결정).

## 9. 변경 이력과 열린 질문
- 2026-11-25 초안
- 열린 질문
  - 관리자 역할과 판정 기준표를 DB에 둘지(IA·PRD)
  - 분석을 다시 돌릴 때 요구사항 ID를 이어 갈 방법
  - 문서 원본을 Supabase Storage에 둘지, 해시만 둘지(보안 결정 17번과 함께)
  - 챗봇용 문서 조각·임베딩 테이블(pgvector) 설계 시점
