# LS 해커톤 — 팀 하네스

## 프로젝트
- 주제·사용자: 미정 (정해지면 한 줄로 채운다)
- 스택: 화면 Next.js(TypeScript) + 엔진·챗봇 Python(Vercel Python 함수, FastAPI) + Supabase(로그인·DB·파일), 배포 Vercel. 근거는 `docs/adr/0001-stack-nextjs-python-supabase.md`
- 실행: `.venv/Scripts/python -m uvicorn api.index:app --port 8000`(엔진) + `npm run dev`(화면, `/api/py/*`는 엔진으로 감) / 시험: `npm run lint`, `npm run build`, `.venv/Scripts/python -m pytest` (실제로 돌려 본 명령만 적는다)

## 소통
- 한국어로 답한다. 결론을 먼저, 선택지는 추천안을 맨 앞에 둔다.

## 브랜치·PR
- main에 직접 푸시하지 않는다. `feat/<기능>`, `fix/<내용>` 브랜치에서 작업하고 PR로 합친다.
- PR은 작게, 기능 하나 단위로. 본문에 무엇을·왜·어떻게 확인했는지 적는다.
- 커밋 메시지: `feat: …`, `fix: …`, `docs: …`, `refactor: …`, `test: …` (설명은 한국어 가능)
- 커밋·푸시·PR 생성은 사람에게 먼저 묻는다.

## 작업 흐름
- 작업 전에 `docs/how-we-build.md`, `docs/discussion-log.md`와 관련 기획 문서를 읽는다.
- 요구사항마다 어느 문서에서 왔는지 적고, PR 설명에 "어느 문서의 어느 요구를 만들었는지" 한 줄을 적는다.
- 판정 로직을 고칠 때는 틀린 사례를 `eval/` 정답 샘플에 먼저 추가하고, 통과할 때까지 고친다.

## 코드
- `.claude/rules/code.md`를 따른다.

## 자율성
- 묻지 않고: 파일 읽기·검색, 프로젝트 안 파일 수정, 테스트 실행
- 먼저 묻기: 커밋·푸시, 새 라이브러리 설치, DB 마이그레이션, 외부 서비스 쓰기·배포, 파일 삭제
- 하지 않기: 비밀 키·토큰을 코드·로그·커밋에 남기기 (`.env`는 커밋 금지, `.env.example`만 올린다)

## 보고
- 실패한 테스트, 건너뛴 일, 확인하지 못한 것은 숨기지 않는다.
