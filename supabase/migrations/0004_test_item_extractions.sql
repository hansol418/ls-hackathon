-- 성적서 추출 저장소(2026-11-25 결정): 같은 성적서를 다시 올리면 AI를 부르지 않고 저장한 시험 항목을 쓴다.
-- Vercel 함수는 파일이 요청 사이에 남지 않아 로컬 파일 저장소 대신 DB에 둔다.
-- 열쇠 = sha256(파일 내용) + AI 표시 이름(모델·생각 깊이) + 지시문 버전. 서버(secret 키)만 읽고 쓴다.

create table public.test_item_extractions (
  cache_key text primary key,
  items jsonb not null,
  created_at timestamptz not null default now()
);

-- RLS를 켜고 정책을 두지 않는다: 로그인 사용자·익명 키로는 읽지도 쓰지도 못하고, secret 키만 통과한다.
alter table public.test_item_extractions enable row level security;
