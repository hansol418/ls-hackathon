-- 분석 결과 저장(Spec-save-results FR-208·212, Plan 단계 A).
-- 되돌리기: drop index public.analysis_runs_one_active_per_case;
--           drop policy documents_owner_select/insert/delete on storage.objects; delete from storage.buckets where id = 'documents';

-- 문서 원본 보관함(비공개). 경로는 {user_id}/{case_id}/{파일 이름}이고 documents.storage_path에 적는다.
-- 서버는 secret 키로 읽어 정책을 거치지 않는다. 연구원은 자기 폴더만 올리고·읽고·지운다.
insert into storage.buckets (id, name, public, file_size_limit)
values ('documents', 'documents', false, 52428800)
on conflict (id) do nothing;

create policy documents_owner_select on storage.objects for select to authenticated
  using (bucket_id = 'documents' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy documents_owner_insert on storage.objects for insert to authenticated
  with check (bucket_id = 'documents' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy documents_owner_delete on storage.objects for delete to authenticated
  using (bucket_id = 'documents' and (storage.foldername(name))[1] = (select auth.uid())::text);

-- 검토 건마다 진행 중이거나 성공한 분석 실행은 하나만(이번 작업은 첫 분석만, 다시 분석은 다음 작업).
-- 동시에 온 두 요청 중 하나만 실행을 만들게 하려고 확인을 코드가 아니라 DB가 한다. 실패한 실행은 몇 개든 남는다.
create unique index analysis_runs_one_active_per_case on public.analysis_runs (case_id)
  where status in ('running', 'succeeded');
