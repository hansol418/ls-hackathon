---
status: accepted
---

# 화면은 Next.js, 엔진은 Python(Vercel 함수), 데이터는 Supabase

화면은 Next.js(React, TypeScript), 판정 엔진과 챗봇은 Python, 로그인·DB·파일은 Supabase로 하고, 둘을 **한 저장소·한 Vercel 프로젝트**에 둔다(Python은 Vercel Python 함수, FastAPI). 2026-11-25 한솔 결정.

Python을 따로 둔 이유는 PDF 표·Excel 읽기 도구가 Python 쪽이 강하고, 정현의 채점 코드(`eval/`, Python)가 엔진의 판정 규칙을 그대로 불러 쓸 수 있어 규칙을 두 번 구현하지 않아도 되기 때문이다. 별도 서버 대신 Vercel 함수를 고른 이유는 새 외부 서비스·계정 없이 배포를 한 번으로 끝내기 위해서다.

## Considered Options
- Next.js 하나(엔진도 TypeScript): 가장 단순하지만 PDF 표 읽기가 약하고, 채점 코드와 규칙이 두 언어로 갈린다.
- Streamlit 하나: 가장 빠르지만 로그인·권한·대시보드 화면 품질이 낮고 Vercel 배포가 어렵다.
- Python 엔진을 별도 서버(Render·Railway 등)에: 시간 제한이 없지만 서비스·배포·인증이 하나씩 더 는다.
- 분석은 로컬, 앱은 결과만: 시연에서 "올리면 바로 대조"를 보여 주기 어렵다.

## Consequences
- Vercel 함수에는 실행 시간 상한이 있다. 분석을 단계(읽기 → 짝짓기 → 판정)별 호출로 나누고 진행 상태를 `analysis_runs`에 남긴다([ERD.md](../ERD.md)). 요금제별 최대 실행 시간은 프로젝트를 만들 때 확인한다.
- Python 함수 묶음은 500 MB 이하로 유지한다(시험·샘플 파일은 `excludeFiles`로 뺀다).
- Supabase 서비스 키와 AI API 키는 Vercel 서버 환경변수에만 둔다.
