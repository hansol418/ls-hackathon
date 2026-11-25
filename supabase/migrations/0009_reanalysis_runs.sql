-- 다시 분석(Spec-demo-connect 후속, 2026-11-26): 검토 건마다 "진행 중" 실행만 하나로 막고, 성공한 실행은 여러 개 둔다.
-- 첫 분석만 받는 규칙(성공 실행이 있으면 거절)은 엔진 코드가 지킨다. 현재 판정은 가장 최근 성공 실행의 판정이다.
-- 되돌리기: drop index public.analysis_runs_one_running_per_case;
--           create unique index analysis_runs_one_active_per_case on public.analysis_runs (case_id) where status in ('running', 'succeeded');
--           (되돌리기 전에 검토 건마다 성공 실행이 하나만 남아 있어야 한다)
drop index public.analysis_runs_one_active_per_case;

-- 같은 검토 건에 동시에 온 두 분석 요청 중 하나만 실행을 만들게 하려고 확인을 DB가 한다(0006과 같은 이유).
create unique index analysis_runs_one_running_per_case on public.analysis_runs (case_id)
  where status = 'running';
