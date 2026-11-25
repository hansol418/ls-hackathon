-- 보안 점검(get_advisors 0028·0029) 반영: public 스키마의 security definer 함수는 /rest/v1/rpc/로 바로 불릴 수 있다.
-- 트리거 함수는 실행 권한이 없어도 트리거로는 돈다(권한은 트리거 만들 때만 본다). 그래서 모두에게서 거둔다.
-- 정책이 쓰는 판별 함수(is_admin, owns_case)는 API에 노출되지 않는 private 스키마로 옮기고 로그인 사용자만 실행하게 한다.

revoke execute on function public.handle_new_user() from public, anon, authenticated;
revoke execute on function public.guard_profile_update() from public, anon, authenticated;
revoke execute on function public.guard_case_update() from public, anon, authenticated;
revoke execute on function public.guard_requirement_update() from public, anon, authenticated;
revoke execute on function public.guard_confirmation_insert() from public, anon, authenticated;

create schema if not exists private;
grant usage on schema private to authenticated;

alter function public.is_admin() set schema private;
alter function public.owns_case(uuid) set schema private;

revoke execute on function private.is_admin() from public, anon;
revoke execute on function private.owns_case(uuid) from public, anon;
grant execute on function private.is_admin() to authenticated;
grant execute on function private.owns_case(uuid) to authenticated;

-- 정책은 함수를 이름이 아닌 번호(OID)로 기억해 그대로 동작한다. 이름으로 부르는 함수 본문만 새 위치로 고친다.
create or replace function public.guard_profile_update() returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  if (select auth.uid()) is null then
    return new;
  end if;
  if new.id <> old.id or new.created_at <> old.created_at then
    raise exception 'profiles: id·created_at은 바꿀 수 없습니다';
  end if;
  if not private.is_admin() and (new.role <> old.role or new.is_active <> old.is_active) then
    raise exception 'profiles: 역할·활성 여부는 관리자만 바꿀 수 있습니다';
  end if;
  if old.id <> (select auth.uid()) and new.display_name <> old.display_name then
    raise exception 'profiles: 이름은 본인만 바꿀 수 있습니다';
  end if;
  return new;
end;
$$;
