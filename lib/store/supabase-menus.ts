"use client";

// 확정 이력(HIST-01)·판정 기준표(ADM-02) 메뉴 읽기. 확정 이력은 RLS로 내 검토 건 것만, 기준표는 로그인한 모두가 읽는다.
import type { CriteriaRow, HistoryEntry } from "../mock-admin";
import { toCriteriaRows, toHistoryEntries, type CriteriaDbRow, type HistoryDbRow } from "./menu-mapping";
import { db, fail } from "./supabase-cases";

const HISTORY = "id, kind, confirmed_verdict, confirmed_reasons, confirmed_missing_conditions, reuse_acceptance, confirm_mode, note, confirmed_at, "
  + "requirements(req_code, review_cases(title)), verdicts(verdict), profiles(display_name)";

export async function listHistory(): Promise<HistoryEntry[]> {
  const { data, error } = await db().from("confirmations").select(HISTORY).order("confirmed_at", { ascending: false }).limit(500);
  if (error) fail("확정 이력 읽기", error);
  return toHistoryEntries(data as unknown as HistoryDbRow[]);
}

export async function listCriteria(): Promise<CriteriaRow[]> {
  // 시드 파일 순서(조항별 묶음)를 지키려고 만든 순서대로 읽는다
  const { data, error } = await db().from("judgement_criteria").select("*").order("created_at").order("id");
  if (error) fail("판정 기준표 읽기", error);
  return toCriteriaRows(data as CriteriaDbRow[]);
}
