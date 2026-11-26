# Plan: 업무 위키 챗봇 (LangGraph ReAct)

| 항목 | 내용 |
|---|---|
| 상태 | **구현** (2026-11-25, 단계 A~F 끝. 화면은 한솔이 디자인·배치를 정한 뒤) |
| 입력 | [Spec-chatbot.md](Spec-chatbot.md) |

## 1. 기술
- `langgraph` 1.2.24(`langgraph.prebuilt.create_react_agent`), `langchain-anthropic` 1.7.12(`ChatAnthropic`), 함께 들어오는 `langchain-core` 1.8.4. 설치 dry-run으로 기존 패키지(anthropic 2.14.0 등) 변화 없음 확인(2026-11-25).
- 모델은 `.env`·Vercel의 `CLAUDE_MODEL`(코드 기본값 없음, 기존 규칙).
- Supabase는 기존 `SupabaseRest`(표준 HTTP).

## 2. 구조와 파일
```
supabase/migrations/0007_chat_and_criteria_seed.sql  신규. chat_messages(본인 읽기, 서버 쓰기) + 판정 기준표 시드 130행
engine/usecases/chat_tools.py    신규. 도구 본체(순수): 검색·매트릭스·목록·기준표·이력·이유 설명. 입력은 결과물 스냅숏·기준표 행·이력 행
engine/usecases/chat.py          신규. 질문 처리 순서: 주인 확인 → 한도 → 맥락 읽기 → 에이전트 → 기록. 포트(ChatAgent, ChatLog, ChatContextSource)
engine/adapters/chat_agent.py    신규. LangGraph ReAct 에이전트(도구 묶기, 시스템 지시문, 루프 상한, 근거·단계 뽑기)
engine/adapters/supabase_chat.py 신규. 맥락 읽기(결과물 스냅숏 재사용 + 기준표 + 같은 사용자의 확정 이력), 기록·오늘 질문 수
api/index.py                     변경. POST /api/py/cases/{case_id}/chat
tests/test_chat_tools.py, tests/test_chat_usecase.py, tests/test_chat_agent.py, tests/test_api_chat.py  신규
docs/wiki-chat.md                신규. 질문 세트와 실측 결과(SC-406)
docs/engine-api.md               변경. 챗봇 요청
```
의존 방향: usecases는 LangGraph·HTTP를 모른다(도구 본체는 순수 함수, 에이전트는 포트 뒤). 어댑터가 도구 본체를 LangChain 도구로 감싼다.

## 3. 단계
- **A** 0007 마이그레이션(테이블 + 시드) 적용·확인
- **B** 도구 본체 — 시험 먼저(SC-401)
- **C** 질문 처리 순서 — 가짜 에이전트·기록소로 시험 먼저(SC-404)
- **D** LangGraph 에이전트 — 도구를 부르는 가짜 모델로 시험 먼저(SC-402·403)
- **E** Supabase 맥락·기록 어댑터 + API(SC-405)
- **F** 실제 질문 세트(SC-406), 기록, 묶음 병합
- **G** 화면(FR-412~416). 원준 PR #25의 `components/chat-widget.tsx`(예시 답) 자리를 실제 챗봇으로 바꾼다. 규칙은 `lib/chatbot/`의 순수 함수(시험 먼저, `node --test`, 새 라이브러리 없음), 토큰은 `@supabase/ssr` 브라우저 세션(이미 있는 의존성)에서 읽는다. 디자인 수치·로봇 그림은 `vibecoding_project`의 `ChatDrawer`·`chat.css`·`chatimg_r.png`(한솔의 이전 프로젝트)를 따른다. 캐릭터 그림은 2026-11-27 LS 마스코트 엘로로(`public/chatbot/ello.png`)로 바꾸고 옛 로봇 그림은 지웠다(PR #48 뒤)

## 4. 테스트 전략
| SC | 수단 |
|---|---|
| SC-401 | `test_chat_tools.py` |
| SC-402·403 | `test_chat_agent.py`(가짜 도구 호출 모델) |
| SC-404 | `test_chat_usecase.py` |
| SC-405 | `test_api_chat.py` |
| SC-406 | `docs/wiki-chat.md` 실측(실제 Claude) |
| SC-407 | 전체 pytest, lint, build |
| SC-408 | `lib/chatbot/*.test.ts` (`npm test`) |
| SC-409 | 브라우저 확인(로컬, 실제 로그인 토큰), `docs/qa/`에 기록 |

## 5. 제약
Always: 시험 먼저, 파일 300줄·함수 40줄, 작업 브랜치에 자주 푸시. Never: 쓰기 도구, 남의 검토 건 맥락, 키·토큰 출력, 문서 속 지시 따르기. 위험: Vercel 함수 크기(라이브러리 추가) — 배포 뒤 확인.
