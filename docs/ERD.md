# ERD: 요구↔시험 대조 도구
> 상태: **적용됨**(Supabase `ls-hackathon`, 2026-11-25, 마이그레이션 0001~0006) · 작성 이한솔 + Claude(2026-11-25, 원준 리뷰 반영) · 용어는 [GLOSSARY.md](../GLOSSARY.md)를 따른다
> DB: Supabase(Postgres). PRD가 아직 없어 F번호 대신 [문제정의.md](문제정의.md)의 결과물·판정 원칙과 [판정결과-모양.md](판정결과-모양.md)를 근거로 쓴다. PRD가 나오면 F번호로 바꾼다.

## 1. ER 다이어그램
```mermaid
erDiagram
    profiles ||--o{ review_cases : "owns"
    review_cases ||--o{ documents : "has"
    review_cases ||--o{ analysis_runs : "is analyzed by"
    documents ||--o{ requirements : "yields"
    documents ||--o{ test_items : "yields"
    requirements ||--o| requirements : "supersedes"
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
        bool is_active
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
        uuid document_id FK "null for manual"
        text origin "ai or manual"
        uuid supersedes_id FK "edited copy of"
        text req_code "R-5"
        text category
        text text_original
        jsonb source_location
        jsonb conditions
        uuid created_by FK "manual only"
        timestamptz excluded_at
        uuid excluded_by FK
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
        text ai_provider
        text prompt_version
        text ai_switch_reason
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
        jsonb evidence "used_test_item_ids notes (quote highlights later)"
        text explanation
        text risk
        jsonb supplementary_test
        jsonb bulk_exclude_reasons
    }
    judgement_criteria {
        uuid id PK
        text part_family "ev_relay or wiper_motor"
        text standard "ISO 16750-4:2023"
        text clause "code G or section"
        text condition_key "temperature"
        numeric min
        bool min_inclusive
        numeric max
        bool max_inclusive
        numeric value
        text unit
        text source_url
        text evidence_level "confirmed researched assumed"
        text version_label
        timestamptz created_at
    }
    confirmations {
        uuid id PK
        uuid requirement_id FK
        uuid verdict_id FK
        text kind "verdict_confirmed reuse_recorded reopened"
        text confirmed_verdict "verdict_confirmed only"
        jsonb confirmed_reasons
        jsonb confirmed_missing_conditions
        text reuse_acceptance "reuse_recorded only"
        text confirm_mode "single or bulk"
        text note
        uuid confirmed_by FK
        timestamptz confirmed_at
    }
    test_item_extractions {
        text cache_key PK "sha256 + AI label + prompt version"
        jsonb items
        timestamptz created_at
    }
```

## 2. 개체 설명
| 테이블 | 의미(용어집) | 근거 | 변경 가능한가 |
|---|---|---|---|
| profiles | 사용자(연구원, 관리자) | 의논 기록 11·17번(로그인) | 본인은 이름만, 관리자는 역할·활성 여부 |
| review_cases | 검토 건 | 문제정의 뼈대 (가)·(나) | 제목만 수정 |
| documents | 요구 문서 / 시험 문서. (나)의 기존 시험 결과도 검토 건마다 시험 문서로 올린다 | 문제정의 결과물, adoption A1·A3 | 아니요. 새 버전은 새 행 |
| requirements | 요구사항과 조건(① 조건 뽑기). AI 원본 + 연구원 추가·수정본 | 판정결과-모양 3절 | AI 원본은 아니요. 연구원은 추가, 제외 표시, 수정본(새 행) |
| test_items | 시험 항목과 조건(① 조건 뽑기) | 판정결과-모양 3절 | 아니요 |
| analysis_runs | 분석 실행 한 번(규칙 버전, 쓴 AI 제공사·모델·지시문 버전, 제공사를 바꾼 이유, 단계 기록). 다시 분석은 연구원이 눌러 새 행을 만든다. AI 기록은 발표 숫자를 어느 설정으로 쟀는지 밝히려는 것(2026-11-25 결정, 정현 C1) | 같은 입력 같은 결과, 흐름 화면(how-we-build 7장) | 서버만 상태를 갱신 |
| judgement_criteria | 판정 기준표: 규격 조항·코드별 조건 기준값(엔진이 숫자를 조회하는 곳). 검토 건과 무관한 공용 자료 | adoption A5·B2(숫자는 조회), 라벨링 지침서 S9(규격 코드 풀기), 2026-11-25 D-1 결정 | 아니요. 서버(시드)만 넣고, 바뀌면 새 `version_label`로 추가 |
| matches | 요구사항 ↔ 시험 항목 짝(② 짝짓기) | 판정결과-모양 4절 | 아니요 |
| verdicts | AI·규칙이 낸 판정 원본(③ 판정·이유) | 판정결과-모양 5절, "AI 원본은 지우지 않는다" | 아니요 |
| confirmations | 확정 이력(판정 확정, 재사용 인정, 다시 검토 열기) | 판정결과-모양 6절, adoption D1·D3 | 아니요. 추가만 한다 |
| test_item_extractions | 성적서 추출 저장소: 같은 성적서(파일 지문)·같은 AI 설정이면 저장한 시험 항목을 다시 쓴다. 다른 테이블과 관계 없음(검토 건과 무관한 엔진 내부 저장소) | 2026-11-25 속도 결정 ①, "성적서는 오래 가지고 있어야"(한솔) | 서버만. 열쇠가 같으면 덮어쓴다 |

## 3. 키와 관계
- 모든 기본 키는 `uuid`(`gen_random_uuid()`). 사람이 읽는 번호(`req_code`, `test_code`)는 검토 건 안에서만 유일하다.
- `review_cases.owner_id → profiles.id`: **RESTRICT**. 사용자는 지우지 않고 비활성화한다(확정 이력 보존).
- `documents`, `requirements`, `test_items`, `analysis_runs` → `review_cases`: **CASCADE**. 단, 확정 이력이 있는 검토 건은 삭제를 막는다(5절).
- `requirements.supersedes_id → requirements.id`: **RESTRICT**. 수정본은 원본이 있어야 의미가 있다.
- `matches`, `verdicts` → `analysis_runs`: **CASCADE**. 실행 기록과 함께 산다.
- `confirmations` → `requirements`, `verdicts`, `profiles`: **RESTRICT**. 확정 이력은 감사 근거라 따라 지워지면 안 된다. `verdict_id`는 판정 확정일 때 어느 AI 판정을 보고 확정했는지 가리킨다(다른 종류는 NULL).

## 4. 값 규칙
- 정해진 값은 enum 대신 **text + CHECK**로 둔다(값이 늘면 한 줄 마이그레이션). 코드 값은 [판정결과-모양.md](판정결과-모양.md) 2절과 같다.
  - `review_cases.kind IN ('same_project','carry_over')`, `carry_over`일 때만 `base_product_name` NOT NULL
  - `documents.side IN ('requirement','test')`, `parse_status IN ('pending','parsed','failed')`
  - `requirements.origin IN ('ai','manual')`. `ai`면 `document_id` NOT NULL, `manual`이면 `created_by` NOT NULL
  - `requirements.category IN ('electrical','performance','durability_env','mechanical','certification')`
  - `test_items.result IN ('pass','fail','not_recorded')`
  - `verdicts.verdict IN ('satisfied','partial','missing','needs_review')`
  - `confirmations.kind IN ('verdict_confirmed','reuse_recorded','reopened')`
    - `verdict_confirmed`: `confirmed_verdict IN ('satisfied','partial','missing')` NOT NULL(**확인 필요는 확정 값이 될 수 없다**), `confirm_mode IN ('single','bulk')` NOT NULL
    - `reuse_recorded`: `reuse_acceptance IN ('accepted','rejected','negotiating')` NOT NULL, 판정 칸은 NULL
    - `reopened`: `note` NOT NULL(다시 연 이유), 판정·재사용 칸은 NULL
  - `matches.confidence BETWEEN 0 AND 1`
  - `verdicts.bulk_exclude_reasons`: 코드 목록(`confidence_below_threshold`, `combined_rows`, `edition_value_compared`, `manual_requirement`). 비어 있으면 일괄 확정 대상
  - `judgement_criteria.evidence_level IN ('confirmed','researched','assumed')`(용어집의 확인 / 조사 / 추정). 범위(`min`·`max`)나 단일 값(`value`) 중 하나는 있어야 함
  - `judgement_criteria (part_family, standard, clause, condition_key, version_label)` 유일
- 여러 행을 봐야 하는 규칙은 CHECK로 못 쓰므로 **insert 전 트리거**로 막는다.
  - 현재 재사용 인정 값은 그 검토 건의 가장 최근 `analysis_runs` 이후에 적힌 마지막 `reuse_recorded`다. 다시 분석하면 미입력으로 돌아간다(계산, 저장하지 않음).
  - `reuse_recorded`: 검토 건이 `carry_over`이고, 그 요구사항의 가장 최근 `verdict_confirmed` 값이 `satisfied`·`partial`이며, 그 뒤에 `reopened`가 없을 때만 허용. 사이에 `reuse_recorded`가 있어도 된다(예: 고객 협의 중 → 인정으로 다시 적기). 마지막 `reuse_recorded`가 현재 재사용 인정 값이다
  - `verdict_confirmed`: 제외 표시된 요구사항에는 허용하지 않음
- 빠진 범위(`missing_conditions`, `confirmed_missing_conditions`)는 `min`, `min_inclusive`, `max`, `max_inclusive`, `unit`으로 경계 포함 여부를 함께 담는다. 목록 조건(진동 축 등)은 범위 대신 `missing_items`(빠진 항목 배열)를 담고, 한 항목에는 둘 중 하나만 있다.
- 근거(`verdicts.evidence`)에는 지금 엔진이 판정에 쓴 시험 항목 번호(`used_test_item_ids`)와 메모(`notes`, 예: 규격판 차이)를 담는다(2026-11-25, [Spec-save-results.md](Spec-save-results.md) Q-1). 인용(`quote`)·강조 구간(`highlights`, `quote` 안 글자 위치, `start` 포함·`end` 제외)은 엔진이 내기 시작하면 같은 칸에 더한다.
- 검토 건마다 **진행 중** 분석 실행은 하나다(`analysis_runs (case_id)` 부분 유일 인덱스 `status = 'running'`, 0009. 0006의 "진행 중·성공 하나"를 바꿈). 성공한 실행은 다시 분석할 때마다 늘어나고, **현재 판정은 가장 최근 성공 실행의 판정**이다. 첫 분석(문서 읽기부터)은 성공 실행이 있으면 엔진 코드가 거절한다.
- 다시 분석은 문서를 다시 읽지 않는다. 지금 살아 있는 요구사항(제외·수정본으로 대체된 것 빼고, 연구원이 추가한 것 포함)과 시험 항목으로 짝·판정·설명만 새 실행으로 다시 한다. 그래서 요구 번호와 확정 이력이 그대로 이어진다(번호 잇기 문제 없음). 실패하면 그 실행의 짝·판정만 지우고 요구사항·시험 항목·확정 이력은 건드리지 않는다.
- 유일 제약
  - `documents (case_id, content_hash)`: 같은 문서를 두 번 올려도 중복되지 않는다(how-we-build 경계값 검사표)
  - `requirements (case_id, req_code)`, `test_items (case_id, test_code)`
  - `verdicts (run_id, requirement_id)`: 한 실행에서 요구사항마다 판정은 하나
- 인덱스: 모든 외래 키, `confirmations (requirement_id, confirmed_at DESC)`(최신 기록 조회)

## 5. 접근 규칙 (RLS)
원칙: **사용자는 자기 검토 건만** 보고 고친다(의논 기록 17번). AI 결과(추출 원본·짝·판정)는 서버만 쓰고, 연구원은 요구사항 추가·제외와 확정 이력만 쓴다. 챗봇은 판정을 바꾸지 못한다(how-we-build 9장).

| 테이블 | 읽기 | 쓰기 | 수정 | 삭제 |
|---|---|---|---|---|
| profiles | 본인. 관리자는 전체(구성원 관리용) | 가입 시 본인 | 본인은 이름만, 관리자는 역할·`is_active` | 없음(비활성화로 대신) |
| judgement_criteria | **로그인한 모두**(읽기 전용) | 서버만(시드) | 서버만 | 서버만 |
| review_cases | owner | owner | owner(제목만) | owner, 확정 이력이 없을 때만 |
| documents | 검토 건 owner | 검토 건 owner | 없음 | 검토 건 owner |
| requirements | 검토 건 owner | 서버(`ai`) / 검토 건 owner(`manual`, `created_by = auth.uid()`) | 검토 건 owner는 **제외 표시만**(`excluded_at`, `excluded_by`) | 없음 |
| test_items, analysis_runs, matches, verdicts | 검토 건 owner | **서버만**(secret 키) | 서버만 | 서버만 |
| confirmations | 검토 건 owner | 검토 건 owner, `confirmed_by = auth.uid()` | **없음** | **없음** |
| test_item_extractions | **서버만** | 서버만 | 서버만 | 서버만 |

- "검토 건 owner" 검사는 `exists (select 1 from review_cases c where c.id = <case_id> and c.owner_id = auth.uid())`로 쓴다.
- RLS는 열 단위로 막지 못하므로 "제외 표시만", "제목만", "이름만" 같은 열 제한은 **update 전 트리거**로 검사한다.
- 관리자 판별은 `profiles.role = 'admin' and is_active`. **관리자는 시스템 관리자**(구성원 초대·역할 변경·비활성화)이며 의사결정권자가 아니다. 관리자도 **남의 검토 건·문서·판정·확정 이력은 볼 수 없다**(2026-11-25 D-1 결정, 의논 기록 17번 "내 데이터만 보기"). 의사결정권자(임원)의 전체 현황 읽기 역할은 다음 단계에서 정한다. 초대 상태·역할 변경 이력은 원준의 IA PR과 함께 맞춘다.
- 뷰를 만들면 `security_invoker = true`로 둔다.
- 서비스(secret) 키는 서버 환경변수에만 둔다(how-we-build 8장). 엔진은 `SUPABASE_URL`, `SUPABASE_SECRET_KEY`로 받고 키는 `apikey` 머리글에만 넣는다.
- `test_item_extractions`는 RLS를 켜고 정책을 두지 않는다. 로그인 사용자·익명 키로는 못 보고 secret 키만 통과한다(보안 점검의 "정책 없음" 안내는 의도한 것).
- 정책이 쓰는 판별 함수(`is_admin`, `owns_case`)는 API에 노출되지 않는 `private` 스키마에 두고 로그인 사용자만 실행한다. 트리거 함수는 모두에게서 실행 권한을 거둔다(0005, 보안 점검 0028·0029 반영).

## 6. 계산 값 (저장하지 않음)
- **현재 판정:** 요구사항마다 확정 값이 있으면 그 값, 없으면(또는 다시 연 뒤 새 확정 전이면) 가장 최근 실행의 AI 판정.
- **검토 건 진행:** 제외되지 않은 요구사항 수, 그중 확정된 수, 확정 대기 수. 저장하면 확정할 때마다 갱신해야 해서 실제와 어긋날 수 있으니 뷰(`case_progress`)로 계산한다.
- **홈 도넛:** 현재 판정별 건수.

## 7. 로컬 데이터와의 대응
| 로컬 | 테이블 | 메모 |
|---|---|---|
| `sim/` 합성 문서 세트(요구 문서, DVP&R, 기존 시험 결과) | documents(+ Storage 파일) | 시연할 때 올리는 입력 |
| `eval/` 개발용 정답셋 | DB에 넣지 않음 | 채점 코드가 파일로 읽어 엔진 출력(requirements `ai`, matches, verdicts)과 비교 |
| 시험용 정답셋 | DB에 넣지 않음 | 정현이 따로 보관. 엔진 담당이 보지 않는다 |

## 8. 마이그레이션 계획 (2026-11-25 적용함)
| 순서 | 파일 | 내용 | 되돌리기 |
|---|---|---|---|
| 1 | `supabase/migrations/0001_profiles_cases_documents.sql` | profiles, review_cases, documents + RLS, 열 제한 트리거 | 세 테이블 drop |
| 2 | `supabase/migrations/0002_extraction.sql` | requirements, test_items, analysis_runs, judgement_criteria + RLS, 제외 표시 트리거 | 네 테이블 drop |
| 3 | `supabase/migrations/0003_judgement.sql` | matches, verdicts, confirmations + RLS, 확정 이력 트리거, `case_progress` 뷰, 인덱스 | 뷰와 세 테이블 drop |
| 4 | `supabase/migrations/0004_test_item_extractions.sql` | 성적서 추출 저장소(서버 전용) | 테이블 drop |
| 5 | `supabase/migrations/0005_lock_function_rpc.sql` | 함수 실행 권한 정리, 판별 함수를 `private` 스키마로 | 함수를 `public`으로 되돌리고 권한 다시 부여 |
| 6 | `supabase/migrations/0006_documents_bucket_and_one_run.sql` | 문서 원본 보관함 `documents`(비공개, 경로 `{user_id}/{case_id}/파일`, 본인 폴더만 올리기·읽기·지우기), 검토 건마다 진행 중·성공 실행 하나 | 정책·인덱스 drop, 버킷 삭제 |
| 9 | `supabase/migrations/0009_reanalysis_runs.sql` | 진행 중 실행만 하나(성공 실행은 여러 개, 다시 분석) | 새 인덱스 drop, 0006 인덱스 다시 만들기(성공 실행이 하나씩일 때만) |
| 10 | `supabase/migrations/0010_criteria_seed_v0_3.sql` | 판정 기준표 시드 v0.3 130행(데이터만, PostgREST로 넣음). v0.2는 이력으로 남고 엔진·화면·챗봇은 최신 판만 쓴다 | `delete … where version_label = 'v0.3-2026-11-25'` |

- 새 프로젝트(빈 DB)라 바로 적용했다(한솔 승인). 적용 뒤 되돌리는 트랜잭션 안에서 가짜 사용자 둘로 접근 규칙 12개를 확인했다: 남의 검토 건·판정 0건, 캐시는 로그인 사용자에게 0건, 확정 전 재사용 인정·연구원 판정 쓰기·요구사항 원문 수정은 막힘, `case_progress`는 확정 전 1/0/1 → 확정 후 1/1/0.

## 9. 설계 메모와 한계
- **조건을 `jsonb`로 둔 이유:** 조건 키가 부품·규격마다 달라 열로 고정하기 어렵다. 규칙 엔진은 파이썬에서 JSON을 읽어 비교하고, DB에서 조건으로 검색할 일은 적다. 대안은 `conditions` 테이블(요구사항·시험 항목 공용)이며, 조건 검색이 필요해지면 바꾼다.
- **`reasons`, `evidence`, `supplementary_test`, 확정 이유·빠진 조건을 `jsonb`로 둔 이유:** 판정 하나에 딸린 묶음이라 따로 조회할 일이 없다. 이유 코드별 집계가 필요하면 뷰로 푼다.
- **확정 이력을 한 테이블에 종류로 둔 이유:** 판정 확정·재사용 인정·다시 열기가 한 요구사항의 시간순 기록이라, 한 곳에 모아야 "언제 왜 바뀌었나"를 한 번에 읽는다. 대안(종류별 테이블)은 권한 정책이 세 배가 된다.
- **분석을 다시 돌리면:** 새 `analysis_runs` 행을 만들고 matches·verdicts를 새로 쓴다. 이전 실행은 지우지 않아 "고치기 전과 후"를 비교할 수 있다. 요구사항을 다시 뽑을 때 ID를 이어 가는 방법은 열린 질문이다.
- **`step_log`(jsonb):** 흐름 화면(후보)을 위해 단계별 상태·건수·시간·오류를 남긴다. 흐름 화면이 채택되면 `run_steps` 테이블로 뺀다.
- 용량(추정): 검토 건당 요구사항 30~40개, 시험 항목 25~35개(정현 추정 기준). 해커톤 규모에서는 성능 걱정이 없다.
- **이번 초안에 넣지 않은 것:** 제품 사양 DB(확장), 보완 시험 계획 초안의 연구원 수정·승인 기록(P3, 핵심 흐름 뒤), 관리자 초대 상태·역할 변경 이력(원준 IA PR과 함께), 챗봇 질문·답 기록과 문서 조각(챗봇 설계 때), 조치 담당 부서(PRD에서 결정).

## 10. 변경 이력과 열린 질문
- 2026-11-25 초안
- 2026-11-25 원준 리뷰(PR #6) 반영: 요구사항 연구원 편집(`origin`, `supersedes_id`, 제외 표시), 확정 이력 종류·확정 이유·빠진 조건 칸, 확정 판정 3종, 빠진 범위 경계 표기, 근거 강조 구간, 계산 값(상태·도넛), `profiles.is_active`와 관리자 최소 권한, (가) 검토 건 재사용 인정 차단, 기존 시험 결과는 검토 건마다 올림
- 2026-11-25 Supabase 적용: 성적서 추출 저장소(`test_item_extractions`) 추가, 함수 권한 정리(0005), 상태를 적용됨으로
- 2026-11-25 분석 결과 저장(0006): 문서 보관함, 실행 하나 규칙, `verdicts.evidence` 내용. 서버가 분석하며 저장하는 흐름은 [Spec-save-results.md](Spec-save-results.md)
- 2026-11-26 다시 분석(0009): 진행 중 실행만 하나, 현재 판정 = 최근 성공 실행, 다시 분석은 지금 요구사항·시험 항목으로 짝·판정·설명만
- 2026-11-25 D 결정 반영: 판정 기준표 테이블(`judgement_criteria`, 로그인 사용자 공용 읽기·서버 시드), 관리자는 구성원 관리만(남의 검토 건 못 봄), 일괄 확정 제외 이유(`verdicts.bulk_exclude_reasons`), 다시 분석은 연구원이 눌러 새 실행
- 열린 질문
  - 의사결정권자(임원) 읽기 역할을 언제 넣을지
  - 분석을 다시 돌릴 때 요구사항 ID를 이어 갈 방법
  - ~~문서 원본을 Supabase Storage에 둘지~~ → **결정(2026-11-25 한솔):** 비공개 보관함 `documents`에 둔다(0006). 서버는 secret 키로 읽고 연구원은 자기 폴더만
  - 챗봇용 문서 조각·임베딩 테이블(pgvector) 설계 시점
