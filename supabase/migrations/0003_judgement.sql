-- ERD 8절 3번: 짝·판정·확정 이력과 검토 건 진행 뷰.
-- 짝·판정은 서버만 쓴다. 확정 이력은 연구원이 추가만 한다(수정·삭제 정책 없음).

create table public.matches (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null references public.analysis_runs (id) on delete cascade,
  requirement_id uuid not null references public.requirements (id) on delete cascade,
  test_item_id uuid not null references public.test_items (id) on delete cascade,
  confidence double precision not null check (confidence between 0 and 1)
);

create table public.verdicts (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null references public.analysis_runs (id) on delete cascade,
  requirement_id uuid not null references public.requirements (id) on delete cascade,
  verdict text not null check (verdict in ('satisfied', 'partial', 'missing', 'needs_review')),
  reasons jsonb not null default '[]'::jsonb,
  missing_conditions jsonb not null default '[]'::jsonb,
  evidence jsonb,
  explanation text,
  risk text,
  supplementary_test jsonb,
  bulk_exclude_reasons jsonb not null default '[]'::jsonb,
  unique (run_id, requirement_id)
);

create table public.confirmations (
  id uuid primary key default gen_random_uuid(),
  requirement_id uuid not null references public.requirements (id) on delete restrict,
  verdict_id uuid references public.verdicts (id) on delete restrict,
  kind text not null check (kind in ('verdict_confirmed', 'reuse_recorded', 'reopened')),
  confirmed_verdict text check (confirmed_verdict in ('satisfied', 'partial', 'missing')),
  confirmed_reasons jsonb,
  confirmed_missing_conditions jsonb,
  reuse_acceptance text check (reuse_acceptance in ('accepted', 'rejected', 'negotiating')),
  confirm_mode text check (confirm_mode in ('single', 'bulk')),
  note text,
  confirmed_by uuid not null references public.profiles (id) on delete restrict,
  confirmed_at timestamptz not null default now(),
  -- 종류마다 채우는 칸이 다르다(4절). 확인 필요는 확정 값이 될 수 없다.
  check (kind <> 'verdict_confirmed' or (
    confirmed_verdict is not null and confirm_mode is not null and verdict_id is not null
    and reuse_acceptance is null)),
  check (kind <> 'reuse_recorded' or (
    reuse_acceptance is not null and confirmed_verdict is null and confirm_mode is null and verdict_id is null)),
  check (kind <> 'reopened' or (
    note is not null and confirmed_verdict is null and reuse_acceptance is null
    and confirm_mode is null and verdict_id is null))
);

create index matches_run_id_idx on public.matches (run_id);
create index matches_requirement_id_idx on public.matches (requirement_id);
create index matches_test_item_id_idx on public.matches (test_item_id);
create index verdicts_requirement_id_idx on public.verdicts (requirement_id);
create index confirmations_requirement_latest_idx on public.confirmations (requirement_id, confirmed_at desc);
create index confirmations_verdict_id_idx on public.confirmations (verdict_id);
create index confirmations_confirmed_by_idx on public.confirmations (confirmed_by);

-- 여러 행을 봐야 하는 확정 규칙은 CHECK로 못 쓰므로 insert 전 트리거로 막는다(4절).
create function public.guard_confirmation_insert() returns trigger
language plpgsql security definer set search_path = ''
as $$
declare
  target public.requirements%rowtype;
  last_confirmed timestamptz;
  last_verdict text;
begin
  select * into target from public.requirements where id = new.requirement_id;

  if new.kind = 'verdict_confirmed' then
    if target.excluded_at is not null then
      raise exception 'confirmations: 제외 표시된 요구사항은 확정할 수 없습니다. 제외를 풀고 확정하세요';
    end if;
    if not exists (select 1 from public.verdicts v where v.id = new.verdict_id and v.requirement_id = new.requirement_id) then
      raise exception 'confirmations: verdict_id가 이 요구사항의 판정이 아닙니다';
    end if;
  end if;

  if new.kind = 'reuse_recorded' then
    if not exists (select 1 from public.review_cases c where c.id = target.case_id and c.kind = 'carry_over') then
      raise exception 'confirmations: 재사용 인정은 기존 결과 재사용(carry_over) 검토 건에서만 적습니다';
    end if;
    select c.confirmed_at, c.confirmed_verdict into last_confirmed, last_verdict
      from public.confirmations c
      where c.requirement_id = new.requirement_id and c.kind = 'verdict_confirmed'
      order by c.confirmed_at desc limit 1;
    if last_verdict is null or last_verdict not in ('satisfied', 'partial') then
      raise exception 'confirmations: 재사용 인정은 충족·부분 충족으로 확정된 요구사항에만 적습니다';
    end if;
    if exists (select 1 from public.confirmations c
               where c.requirement_id = new.requirement_id and c.kind = 'reopened'
                 and c.confirmed_at > last_confirmed) then
      raise exception 'confirmations: 다시 검토가 열린 요구사항입니다. 먼저 다시 확정하세요';
    end if;
  end if;

  return new;
end;
$$;

create trigger confirmations_guard_insert
  before insert on public.confirmations
  for each row execute function public.guard_confirmation_insert();

alter table public.matches enable row level security;
alter table public.verdicts enable row level security;
alter table public.confirmations enable row level security;

create policy matches_select on public.matches for select to authenticated
  using (public.owns_case((select r.case_id from public.analysis_runs r where r.id = run_id)));
create policy verdicts_select on public.verdicts for select to authenticated
  using (public.owns_case((select r.case_id from public.analysis_runs r where r.id = run_id)));

create policy confirmations_select on public.confirmations for select to authenticated
  using (public.owns_case((select q.case_id from public.requirements q where q.id = requirement_id)));
create policy confirmations_insert on public.confirmations for insert to authenticated
  with check (
    confirmed_by = (select auth.uid())
    and public.owns_case((select q.case_id from public.requirements q where q.id = requirement_id))
  );

-- 검토 건 진행(6절): 저장하면 확정할 때마다 어긋날 수 있어 뷰로 계산한다.
-- 대상: 제외되지 않고 수정본으로 대체되지 않은 요구사항. 확정됨: 판정 확정·다시 열기 중 마지막이 판정 확정.
create view public.case_progress with (security_invoker = true) as
with live as (
  select q.id, q.case_id from public.requirements q
  where q.excluded_at is null
    and not exists (select 1 from public.requirements n where n.supersedes_id = q.id)
),
latest as (
  select distinct on (c.requirement_id) c.requirement_id, c.kind
  from public.confirmations c
  where c.kind in ('verdict_confirmed', 'reopened')
  order by c.requirement_id, c.confirmed_at desc
)
select
  rc.id as case_id,
  count(live.id) as requirement_count,
  count(live.id) filter (where latest.kind = 'verdict_confirmed') as confirmed_count,
  count(live.id) filter (where latest.kind is distinct from 'verdict_confirmed') as pending_count
from public.review_cases rc
left join live on live.case_id = rc.id
left join latest on latest.requirement_id = live.id
group by rc.id;
