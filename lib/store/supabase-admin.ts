"use client";

// 확정 이력·판정 기준표 읽기(브라우저 Supabase 연결, RLS로 이력은 내 것만, 기준표는 로그인한 모두). 쓰지 않는다.
import type { CriteriaRow, HistoryEntry } from "../mock-admin";
import { criteriaRows, historyEntries, type CriteriaDbRow, type HistoryRow } from "./admin-mapping";
import { db, fail } from "./supabase-cases";

const HISTORY =
  "id, kind, confirmed_verdict, confirmed_reasons, reuse_acceptance, confirm_mode, note, confirmed_at, " +
  "requirements(req_code, review_cases(title)), verdicts(verdict), profiles(display_name)";

export async function listHistory(): Promise<HistoryEntry[]> {
  const { data, error } = await db().from("confirmations").select(HISTORY).order("confirmed_at", { ascending: false });
  if (error) fail("확정 이력 읽기", error);
  return historyEntries((data ?? []) as unknown as HistoryRow[]);
}

const CRITERIA =
  "id, part_family, standard, clause, condition_key, min, min_inclusive, max, max_inclusive, value, unit, source_url, evidence_level, version_label";

// 시드가 새 버전으로 추가되면 옛 버전 행이 함께 남을 수 있어서, 가장 새 버전만 보여 준다(버전 이름은 v0.N-날짜 꼴이라 글자 순서가 곧 새 순서다).
export async function listCriteria(): Promise<CriteriaRow[]> {
  const { data, error } = await db().from("judgement_criteria").select(CRITERIA)
    .order("part_family").order("standard").order("clause").order("condition_key");
  if (error) fail("판정 기준표 읽기", error);
  const rows = (data ?? []) as unknown as CriteriaDbRow[];
  const latest = rows.reduce((best, row) => (row.version_label > best ? row.version_label : best), "");
  return criteriaRows(rows.filter((row) => row.version_label === latest));
}
