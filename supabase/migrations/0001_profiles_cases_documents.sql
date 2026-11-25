-- ERD(docs/ERD.md) 8절 1번: 사용자·검토 건·문서. 정해진 값은 enum 대신 text + CHECK(값이 늘면 한 줄 마이그레이션).
-- 접근 규칙(5절): 사용자는 자기 검토 건만. 관리자는 구성원 관리만 하고 남의 검토 건은 못 본다(D-1 결정).

create table public.profiles (
  id uuid primary key references auth.users (id) on delete restrict,
  display_name text not null default '',
  role text not null default 'researcher' check (role in ('researcher', 'admin')),
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create table public.review_cases (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references public.profiles (id) on delete restrict,
  title text not null,
  kind text not null check (kind in ('same_project', 'carry_over')),
  customer_name text,
  base_product_name text,
  created_at timestamptz not null default now(),
  -- (나) 기존 결과 재사용이면 기반 제품 이름이 있어야 한다
  check (kind <> 'carry_over' or base_product_name is not null)
);

create table public.documents (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references public.review_cases (id) on delete cascade,
  side text not null check (side in ('requirement', 'test')),
  file_name text not null,
  storage_path text,
  version_label text,
  language text,
  content_hash text not null,
  parse_status text not null default 'pending' check (parse_status in ('pending', 'parsed', 'failed')),
  created_at timestamptz not null default now(),
  unique (case_id, content_hash)
);

create index review_cases_owner_id_idx on public.review_cases (owner_id);
create index documents_case_id_idx on public.documents (case_id);

-- 판별 함수: 정책 안에서 다른 테이블을 읽을 때 RLS가 서로를 부르지 않게 security definer로 둔다.
create function public.is_admin() returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid()) and p.role = 'admin' and p.is_active
  );
$$;

create function public.owns_case(target_case uuid) returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists (
    select 1 from public.review_cases c
    where c.id = target_case and c.owner_id = (select auth.uid())
  );
$$;

-- 가입하면 profiles 행을 만든다(이름은 가입 정보에 있으면 쓴다).
create function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.profiles (id, display_name)
  values (new.id, coalesce(new.raw_user_meta_data ->> 'display_name', ''));
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- RLS는 열 단위로 막지 못해 "이름만", "제목만" 같은 제한은 update 전 트리거로 검사한다(5절).
-- 서버(secret 키)와 마이그레이션은 auth.uid()가 없으므로 검사하지 않는다.
create function public.guard_profile_update() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  if (select auth.uid()) is null then
    return new;
  end if;
  if new.id <> old.id or new.created_at <> old.created_at then
    raise exception 'profiles: id·created_at은 바꿀 수 없습니다';
  end if;
  if not public.is_admin() and (new.role <> old.role or new.is_active <> old.is_active) then
    raise exception 'profiles: 역할·활성 여부는 관리자만 바꿀 수 있습니다';
  end if;
  if old.id <> (select auth.uid()) and new.display_name <> old.display_name then
    raise exception 'profiles: 이름은 본인만 바꿀 수 있습니다';
  end if;
  return new;
end;
$$;

create trigger profiles_guard_update
  before update on public.profiles
  for each row execute function public.guard_profile_update();

create function public.guard_case_update() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  if (select auth.uid()) is null then
    return new;
  end if;
  if (new.owner_id, new.kind, new.customer_name, new.base_product_name, new.created_at)
     is distinct from (old.owner_id, old.kind, old.customer_name, old.base_product_name, old.created_at) then
    raise exception 'review_cases: 검토 건은 제목만 바꿀 수 있습니다';
  end if;
  return new;
end;
$$;

create trigger review_cases_guard_update
  before update on public.review_cases
  for each row execute function public.guard_case_update();

alter table public.profiles enable row level security;
alter table public.review_cases enable row level security;
alter table public.documents enable row level security;

create policy profiles_select on public.profiles for select to authenticated
  using (id = (select auth.uid()) or public.is_admin());
create policy profiles_insert on public.profiles for insert to authenticated
  with check (id = (select auth.uid()));
create policy profiles_update on public.profiles for update to authenticated
  using (id = (select auth.uid()) or public.is_admin())
  with check (id = (select auth.uid()) or public.is_admin());

create policy review_cases_select on public.review_cases for select to authenticated
  using (owner_id = (select auth.uid()));
create policy review_cases_insert on public.review_cases for insert to authenticated
  with check (owner_id = (select auth.uid()));
create policy review_cases_update on public.review_cases for update to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy review_cases_delete on public.review_cases for delete to authenticated
  using (owner_id = (select auth.uid()));

create policy documents_select on public.documents for select to authenticated
  using (public.owns_case(case_id));
create policy documents_insert on public.documents for insert to authenticated
  with check (public.owns_case(case_id));
create policy documents_delete on public.documents for delete to authenticated
  using (public.owns_case(case_id));
