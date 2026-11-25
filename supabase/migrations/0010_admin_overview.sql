-- 관리자 홈의 전체 진행 현황(건수만). 관리자는 남의 검토 건·문서·판정 원문을 볼 수 없다(D-1 결정, RLS가 막는다).
-- 그래서 건수·퍼센트처럼 내용이 없는 집계만 이 함수로 돌려준다. 호출한 사람이 관리자가 아니면 예외로 끝낸다.
-- 이름·검토 건 제목·요구 문장·메모는 돌려주지 않는다.

create or replace function public.admin_overview() returns jsonb
language plpgsql stable security definer set search_path = ''
as $$
declare
  result jsonb;
begin
  if not private.is_admin() then
    raise exception 'admin_overview: 관리자만 부를 수 있습니다' using errcode = '42501';
  end if;

  with live as (
    -- 제외되지 않고 수정본으로 대체되지 않은 요구사항(case_progress 뷰와 같은 대상)
    select q.id, q.case_id from public.requirements q
    where q.excluded_at is null
      and not exists (select 1 from public.requirements n where n.supersedes_id = q.id)
  ),
  latest_confirmation as (
    select distinct on (c.requirement_id) c.requirement_id, c.kind, c.confirmed_verdict
    from public.confirmations c
    where c.kind in ('verdict_confirmed', 'reopened')
    order by c.requirement_id, c.confirmed_at desc
  ),
  ai_verdict as (
    -- 가장 최근 *성공한* 실행의 판정(다시 분석이 실패하거나 진행 중이어도 현재 판정이 흔들리지 않게)
    select distinct on (v.requirement_id) v.requirement_id, v.verdict
    from public.verdicts v
    join public.analysis_runs r on r.id = v.run_id and r.status = 'succeeded'
    order by v.requirement_id, r.started_at desc
  ),
  current_verdict as (
    -- 현재 판정 = 마지막이 판정 확정이면 그 확정 값, 아니면 AI·규칙 판정
    select live.id, live.case_id,
           (lc.kind = 'verdict_confirmed') as confirmed,
           case when lc.kind = 'verdict_confirmed' then lc.confirmed_verdict else av.verdict end as verdict
    from live
    left join latest_confirmation lc on lc.requirement_id = live.id
    left join ai_verdict av on av.requirement_id = live.id
  ),
  per_case as (
    select rc.id,
           count(cv.id) as total,
           count(cv.id) filter (where cv.confirmed) as confirmed
    from public.review_cases rc
    left join current_verdict cv on cv.case_id = rc.id
    group by rc.id
  ),
  weeks as (
    select (date_trunc('week', (now() at time zone 'Asia/Seoul')) - (n * interval '1 week')) as week_start
    from generate_series(0, 5) as n
  ),
  weekly as (
    select w.week_start,
           count(c.id) as confirmed
    from weeks w
    left join public.confirmations c
      on c.kind = 'verdict_confirmed'
     and date_trunc('week', (c.confirmed_at at time zone 'Asia/Seoul')) = w.week_start
    group by w.week_start
  )
  select jsonb_build_object(
    'members', jsonb_build_object(
      'active',     (select count(*) from public.profiles where is_active),
      'inactive',   (select count(*) from public.profiles where not is_active),
      'admin',      (select count(*) from public.profiles where role = 'admin'),
      'researcher', (select count(*) from public.profiles where role = 'researcher')
    ),
    'cases', jsonb_build_object(
      'total',       (select count(*) from per_case),
      'finished',    (select count(*) from per_case where total > 0 and confirmed = total),
      'in_progress', (select count(*) from per_case where confirmed > 0 and confirmed < total),
      'not_started', (select count(*) from per_case where confirmed = 0)
    ),
    'requirements', jsonb_build_object(
      'total',     (select count(*) from current_verdict),
      'confirmed', (select count(*) from current_verdict where confirmed)
    ),
    'verdicts', jsonb_build_object(
      'satisfied',    (select count(*) from current_verdict where verdict = 'satisfied'),
      'partial',      (select count(*) from current_verdict where verdict = 'partial'),
      'missing',      (select count(*) from current_verdict where verdict = 'missing'),
      'needs_review', (select count(*) from current_verdict where verdict = 'needs_review')
    ),
    'criteria', jsonb_build_object(
      -- 판정 기준표: 가장 새 판(이름이 v0.N-날짜 꼴이라 글자 순서가 새 순서)의 이름과 행 수
      'version', (select max(version_label) from public.judgement_criteria),
      'rows',    (select count(*) from public.judgement_criteria
                  where version_label = (select max(version_label) from public.judgement_criteria))
    ),
    'weekly', (
      select coalesce(jsonb_agg(jsonb_build_object(
        'label', to_char(week_start, 'FMMM/FMDD'),
        'confirmed', confirmed
      ) order by week_start), '[]'::jsonb)
      from weekly
    )
  ) into result;

  return result;
end;
$$;

-- 5절(보안): 로그인한 사용자만 부를 수 있고, 안에서 관리자인지 다시 확인한다.
revoke execute on function public.admin_overview() from public, anon;
grant execute on function public.admin_overview() to authenticated;
