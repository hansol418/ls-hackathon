-- 업무 위키 챗봇 기록(Spec-chatbot FR-408, Plan 단계 A).
-- 되돌리기: drop table public.chat_messages;

-- 챗봇 질문·답·도구 기록. 서버(secret 키)만 쓰고, 연구원은 자기 기록만 읽는다. 검토 건을 지우면 함께 지운다.
create table public.chat_messages (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references public.review_cases (id) on delete cascade,
  user_id uuid not null references public.profiles (id) on delete cascade,
  question text not null,
  answer text,
  steps jsonb not null default '[]'::jsonb,
  sources jsonb not null default '[]'::jsonb,
  status text not null default 'answered' check (status in ('answered', 'failed')),
  created_at timestamptz not null default now()
);

create index chat_messages_user_created_idx on public.chat_messages (user_id, created_at desc);
create index chat_messages_case_id_idx on public.chat_messages (case_id);

alter table public.chat_messages enable row level security;
create policy chat_messages_select_own on public.chat_messages for select to authenticated
  using (user_id = (select auth.uid()));
