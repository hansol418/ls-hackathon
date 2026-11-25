# 엔진 API 사용법 (화면용)

> 대상: 화면 담당(원준). 근거: [Spec-save-results.md](Spec-save-results.md)(분석하며 저장), [Spec-engine-speed.md](Spec-engine-speed.md)(따로 읽기), [ERD.md](ERD.md). 2026-11-25 기준.

## 한 줄 요약
화면은 **검토 건과 문서를 직접 저장**하고(Supabase, 본인 것만), **분석은 서버에 한 번 요청**한다. 서버가 읽기 → 짝 → 판정 → 설명을 돌리며 단계마다 DB에 저장하니, 화면은 그동안 1~2초마다 표를 읽어 나온 것부터 띄운다.

## 순서 (저장하는 분석, 시연·실사용)
| 순서 | 누가 | 하는 일 | 쓰는 곳 |
|---|---|---|---|
| 1 | 화면 | 로그인(Supabase Auth). 가입하면 `profiles`가 자동으로 생긴다 | Supabase JS |
| 2 | 화면 | 검토 건 만들기: `review_cases` insert(`owner_id` = 로그인 사용자, `kind`, (나)면 `base_product_name`) | REV-01-M1 |
| 3 | 화면 | 파일을 보관함 `documents` 버킷에 올리기. 경로는 **`{user_id}/{case_id}/{아무 파일 이름}`**(첫 폴더가 본인 id가 아니면 막힘) | REV-02a·02b |
| 4 | 화면 | `documents` insert: `case_id`, `side`(`requirement`/`test`), `file_name`(원래 이름, 문서 번호·판을 여기서 읽음), `storage_path`(3의 경로), `content_hash`(sha256) | REV-02a·02b |
| 5 | 화면 → 서버 | `POST /api/py/cases/{case_id}/analyze`, 머리글 `Authorization: Bearer <로그인 access_token>`. 본문 없음. **끝날 때까지 기다린다**(C-DEV-02 로컬 약 23초) | "분석" 버튼 |
| 6 | 화면 | 5를 기다리는 동안 1~2초마다 읽기: `analysis_runs`(`status`, `step_log`), `requirements`, `verdicts` | REV-02f·02a·02c |

- 요구 문서는 검토 건마다 **하나**. (가)는 그 프로젝트의 시험 문서, (나)는 기반 제품의 기존 시험 결과를 `side = test`로 올린다.
- 형식: Word(.docx), Excel(.xlsx), 텍스트 PDF. 파일 하나 50 MB까지(보관함 설정).
- `analyze`는 첫 분석(문서 읽기부터)만 한다. 한 번 성공한 검토 건에 다시 요청하면 409(`succeeded`). 다음부터는 아래 "다시 분석"을 쓴다.
- **판정 기준표(S9, 규칙 0.3.0):** 요구가 규격 코드만 적었으면("ISO 16750-4 code G") 기준표의 최신 판 값으로 풀어 판정한다. 풀었으면 `verdicts.evidence.notes`에 "규격 코드를 판정 기준표로 풀었음: …"이 남는다.

### 6에서 읽을 것
| 표 | 언제 생김(로컬 실측) | 화면 |
|---|---|---|
| `analysis_runs.step_log` | 단계마다 `[{step, status, count, seconds}]`. `step`: `extract` → `match` → `judge` → `explain` | 처리 과정(REV-02f), 진행 표시 |
| `requirements`, `test_items` | 약 10초(`extract` 끝) | 요구 표(REV-02a), 기존 시험 결과(REV-02b) |
| `verdicts`, `matches` | 약 17초(`judge` 끝) | 대조 결과(REV-02c) |
| `verdicts.explanation`·`risk`·`supplementary_test` | 약 23초(`explain` 끝, 충족 아닌 것만) | 근거 패널(REV-02c-S1) |
| `analysis_runs.status` | `running` → `succeeded` / `failed` | 완료·실패 표시 |

- `verdicts.evidence` = `{used_test_item_ids: [시험 번호], notes: [메모]}`. 근거 패널에서 쓴 시험 항목을 찾을 때 `test_items.test_code`와 맞춘다.
- `verdicts.requirement_id`, `matches.*_id`는 행 번호(uuid)다. 화면에 보이는 번호는 `requirements.req_code`(R-001…), `test_items.test_code`(문서의 시험 번호).
- 확정·재사용 인정·다시 열기는 화면이 `confirmations`에 insert(`verdict_id` = 확정하는 판정 행). 규칙은 ERD 4·5절.

### 5의 오류
| 상태 | `error.code` | 뜻 | 화면 |
|---|---|---|---|
| 401 | `AUTH_REQUIRED` | 토큰 없음·만료 | 다시 로그인 |
| 404 | `CASE_NOT_FOUND` | 검토 건이 없거나 남의 것 | 목록으로 |
| 409 | `ANALYSIS_EXISTS` | 분석 중이거나 이미 분석됨(`where`에 상태) | 분석 중 표시 / "이미 분석됨" |
| 400 | `DOCUMENTS_INVALID` | 요구 문서 0개·2개 이상, 보관함에 파일 없음, 요구 문서를 읽지 못함 | 문서 다시 올리기 |
| 502 | `AI_FAILED` | AI 실패. 서버가 반쪽 결과를 지우고 실행을 `failed`로 남김 | "다시 분석" 버튼(같은 검토 건에 다시 요청 가능) |
| 503 | `STORE_FAILED` | DB·보관함 호출 실패(`where`에 무엇을 하다가) | 잠시 뒤 다시 |
| 500 | `AI_SETTINGS_MISSING`, `STORE_SETTINGS_MISSING` | 서버 설정 없음 | 관리자에게 |

모든 오류는 `{"error": {"code", "where", "cause", "hint"}}` 모양이고 `hint`를 그대로 보여 줘도 된다.

## 다시 분석 (ERD 0009)
| 요청 | 받는 것 |
|---|---|
| `POST /api/py/cases/{case_id}/reanalyze` + `Authorization: Bearer <토큰>` | `analyze`와 같은 모양 `{run_id, status, counts, ai}` |

- 문서를 다시 읽지 않는다. 지금의 요구사항(제외·수정본으로 대체된 것 빼고, 연구원이 추가·고친 것 포함)과 시험 항목으로 짝 → 판정 → 설명만 새 실행으로 다시 한다. 요구 번호와 확정 이력이 그대로 이어진다
- 현재 판정 = 가장 최근 **성공** 실행의 판정. 재사용 인정은 다시 분석하면 미입력으로 돌아간다(이전 값은 확정 이력에 남음)
- 실패하면 그 실행의 짝·판정만 지우고 이전 결과를 그대로 둔다. 첫 분석 전이면 409 `NO_ANALYSIS`, 이미 진행 중이면 409 `ANALYSIS_EXISTS`
- 연구원이 직접 넣은 요구는 조건을 뽑지 않아 보통 확인 필요(값 없음)나 누락(짝 없음)으로 나온다

## 요구사항 고치기 (화면이 직접, RLS)
- 추가: `requirements` insert(`origin = manual`, `req_code` 다음 번호, `created_by` = 본인)
- 고치기: 원본은 두고 수정본을 새 행으로 insert(`supersedes_id` = 원본). 원본은 화면에서 제외로 보인다
- 제외·다시 포함: `excluded_at`·`excluded_by`(본인)만 바꾼다. 다른 칸은 바꿀 수 없다(트리거)

## 구성원 관리 (ADM-01, 관리자만)
회원 가입은 없다. 관리자가 계정을 만든다(2026-11-26 한솔 결정 A).

| 요청 | 받는 것 |
|---|---|
| `GET /api/py/admin/members` | `{members: [{id, email, display_name, role, is_active, created_at}]}` |
| `POST /api/py/admin/members`, 본문 `{email, display_name, role, password}` | `{id}`. 이메일 확인 없이 바로 쓸 수 있는 계정. 비밀번호 6자 이상 |
| `PATCH /api/py/admin/members/{id}`, 본문 `{role?, is_active?}` | `{id}`. 비활성화하면 로그인도 막힌다(Auth ban), 다시 사용하면 풀린다 |

- 오류: 401, 403 `ADMIN_ONLY`(관리자 아님), 400 `MEMBER_INVALID`(이메일·이름·역할·비밀번호, 자기 자신 바꾸기), 409 `MEMBER_EXISTS`
- 삭제는 없다(확정 이력이 확정자를 가리킨다). 자기 역할·사용 여부는 바꿀 수 없다(마지막 관리자가 잠기지 않게)

## 결과물 (REV-02c 내보내기, REV-02d)
분석이 성공한 검토 건이면 언제든 받는다. 확정할 때마다 다시 요청하면 최신 확정이 반영된다(저장하지 않고 그때 계산).

| 요청 | 받는 것 |
|---|---|
| `GET /api/py/cases/{case_id}/outputs` + `Authorization: Bearer <토큰>` | JSON: `matrix`(Compliance Matrix 행), `dr_items`(부분 검증·누락), `counts`(판정별 건수), `plan`(보완 시험 계획 초안 행), `unrecorded_reuse`((나) 재사용 인정 미입력 건수, 내보내기 전 알림용) |
| `GET /api/py/cases/{case_id}/outputs.xlsx` + 같은 머리글 | Excel 파일 하나, 시트 셋(Compliance Matrix · DR 요약 · 보완 시험 계획 초안) |

- `matrix` 행: `code`, `text`, `category`, `source`, `tests`(짝 시험 번호), `verdict`(현재 판정), `reasons`, `missing`, `explanation`, `risk`, `supplementary`, `confirmed`, `confirmed_by`, `confirmed_at`, `reuse`((가)는 `null`, (나)는 `accepted`·`rejected`·`negotiating`·`unrecorded`)
- 현재 판정 = 확정 값이 있으면 확정 값, 없으면 최근 분석의 AI 판정(다시 열기 뒤 새 확정 전이면 AI 판정)
- 확정자 이름은 `profiles.display_name`이다. **가입할 때 이름을 넣어 주세요**(비어 있으면 사용자 번호가 나옴)
- 오류: 401·404는 분석 요청과 같고, 분석이 성공한 적 없으면 409 `NO_ANALYSIS`
- 브라우저에서 Excel을 받을 때는 `fetch`로 토큰을 붙여 받은 뒤 Blob으로 저장한다(링크로 열면 토큰이 안 붙음)

## 업무 위키 챗봇 (CHAT-01)
검토 건 화면의 오른쪽 패널에서 묻는다. 분석 전이어도 기준표·이력 질문은 된다. **판정은 바꾸지 못한다**(확정은 확정 단계에서).

| 요청 | 받는 것 |
|---|---|
| `POST /api/py/cases/{case_id}/chat` + `Authorization: Bearer <토큰>`, 본문 `{"question": "…", "history": [{"role": "user"\|"assistant", "content": "…"}]}` | `{"answer", "sources", "steps"}` |

- `history`는 화면이 들고 있는 앞선 대화(최근 10개까지 씀). 서버는 대화를 이어 붙여 저장하지 않고 질문·답만 `chat_messages`에 남긴다
- `sources`: 답에 쓴 근거. `{"kind": "requirement"|"test_item", "code"}`, `{"kind": "criterion", "standard", "clause"}`, `{"kind": "history", "case_title", "code"}`. 요구·시험 번호를 누르면 근거 패널로 이어 주면 좋다
- `steps`: 부른 도구와 입력(`[{"tool", "input"}]`). "어떻게 찾았나" 접기용
- 한 질문 5~11초(실측, 드물게 더 김). 답이 올 때까지 "찾는 중" 표시를 권한다
- 오류: 401·404는 분석 요청과 같음, 400 `INPUT_INVALID`(빈 질문·2,000자 초과·잘못된 role), 429 `CHAT_LIMIT`(한 사람 하루 100번, 한국 날짜 기준), 502 `AI_FAILED`(`where`: `chat`, 도구 8번 넘게 부르거나 Claude 실패)

## 저장하지 않는 단계별 API (개발·채점용, 그대로 있음)
문서를 base64로 보내고 결과를 응답으로만 받는다(파일 합계 약 3.3 MB까지). 화면 연결에는 위의 저장하는 분석을 쓴다.

| 요청 | 받는 것 |
|---|---|
| `POST /api/py/analyze/extract/requirements` / `.../extract/tests` / `.../extract` | 요구사항·시험 항목 |
| `POST /api/py/analyze/match` | 짝 |
| `POST /api/py/judge` | 판정(AI 없음) |
| `POST /api/py/analyze/explain` | 설명 |
