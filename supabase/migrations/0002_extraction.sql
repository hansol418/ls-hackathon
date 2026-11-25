-- ERD 8절 2번: 요구사항·시험 항목·분석 실행·판정 기준표.
-- AI 결과(ai 요구사항, 시험 항목, 분석 실행)는 서버(secret 키)만 쓴다. 연구원은 요구사항 추가(manual)와 제외 표시만.

create table public.requirements (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references public.review_cases (id) on delete cascade,
  document_id uuid references public.documents (id) on delete cascade,
  origin text not null check (origin in ('ai', 'manual')),
  supersedes_id uuid references public.requirements (id) on delete restrict,
  req_code text not null,
  category text check (category in ('electrical', 'performance', 'durability_env', 'mechanical', 'certification')),
  text_original text not null,
  source_location jsonb,
  conditions jsonb not null default '[]'::jsonb,
  created_by uuid references public.profiles (id) on delete restrict,
  created_at timestamptz not null default now(),
  excluded_at timestamptz,
  excluded_by uuid references public.profiles (id) on delete restrict,
  unique (case_id, req_code),
  check (origin <> 'ai' or document_id is not null),
  check (origin <> 'manual' or created_by is not null)
);

create table public.test_items (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references public.review_cases (id) on delete cascade,
  document_id uuid not null references public.documents (id) on delete cascade,
  test_code text not null,
  text_original text not null,
  result text not null check (result in ('pass', 'fail', 'not_recorded')),
  source_location jsonb,
  conditions jsonb not null default '[]'::jsonb,
  unique (case_id, test_code)
);

create table public.analysis_runs (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references public.review_cases (id) on delete cascade,
  status text not null default 'running' check (status in ('running', 'succeeded', 'failed')),
  rule_version text,
  model_name text,
  ai_provider text,
  prompt_version text,
  ai_switch_reason text,
  step_log jsonb not null default '[]'::jsonb,
  started_at timestamptz not null default now(),
  finished_at timestamptz
);

create table public.judgement_criteria (
  id uuid primary key default gen_random_uuid(),
  part_family text not null,
  standard text not null,
  clause text not null,
  condition_key text not null,
  min numeric,
  min_inclusive boolean,
  max numeric,
  max_inclusive boolean,
  value numeric,
  unit text,
  source_url text,
  evidence_level text not null check (evidence_level in ('confirmed', 'researched', 'assumed')),
  version_label text not null default 'v0.1',
  created_at timestamptz not null default now(),
  unique (part_family, standard, clause, condition_key, version_label),
  check (min is not null or max is not null or value is not null)
);

create index requirements_case_id_idx on public.requirements (case_id);
create index requirements_document_id_idx on public.requirements (document_id);
create index requirements_supersedes_id_idx on public.requirements (supersedes_id);
create index requirements_created_by_idx on public.requirements (created_by);
create index requirements_excluded_by_idx on public.requirements (excluded_by);
create index test_items_case_id_idx on public.test_items (case_id);
create index test_items_document_id_idx on public.test_items (document_id);
create index analysis_runs_case_id_idx on public.analysis_runs (case_id);

-- 연구원은 요구사항을 "제외 표시"만 바꿀 수 있다(5절). AI 원본은 채점의 ① 층 원본이라 고치지 않는다.
create function public.guard_requirement_update() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  if (select auth.uid()) is null then
    return new;
  end if;
  if (new.case_id, new.document_id, new.origin, new.supersedes_id, new.req_code, new.category,
      new.text_original, new.source_location, new.conditions, new.created_by, new.created_at)
     is distinct from
     (old.case_id, old.document_id, old.origin, old.supersedes_id, old.req_code, old.category,
      old.text_original, old.source_location, old.conditions, old.created_by, old.created_at) then
    raise exception 'requirements: 요구사항은 제외 표시만 바꿀 수 있습니다. 고치려면 수정본(새 행, supersedes_id)을 만드세요';
  end if;
  if new.excluded_at is not null and new.excluded_by is distinct from (select auth.uid()) then
    raise exception 'requirements: 제외 표시는 본인 이름(excluded_by = 본인)으로만 남깁니다';
  end if;
  return new;
end;
$$;

create trigger requirements_guard_update
  before update on public.requirements
  for each row execute function public.guard_requirement_update();

alter table public.requirements enable row level security;
alter table public.test_items enable row level security;
alter table public.analysis_runs enable row level security;
alter table public.judgement_criteria enable row level security;

create policy requirements_select on public.requirements for select to authenticated
  using (public.owns_case(case_id));
create policy requirements_insert_manual on public.requirements for insert to authenticated
  with check (public.owns_case(case_id) and origin = 'manual' and created_by = (select auth.uid()));
create policy requirements_update_exclusion on public.requirements for update to authenticated
  using (public.owns_case(case_id)) with check (public.owns_case(case_id));

create policy test_items_select on public.test_items for select to authenticated
  using (public.owns_case(case_id));
create policy analysis_runs_select on public.analysis_runs for select to authenticated
  using (public.owns_case(case_id));

-- 판정 기준표는 검토 건과 무관한 공용 자료라 로그인한 모두가 읽는다(D-1). 쓰기는 서버(시드)만.
create policy judgement_criteria_select on public.judgement_criteria for select to authenticated
  using (true);
