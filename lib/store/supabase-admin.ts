"use client";

// 관리자 홈의 전체 진행 현황. 건수만 돌려주는 DB 집계 함수(supabase/migrations/0010_admin_overview.sql)를 부른다. 읽기만 한다.
import { parseOverview, type AdminOverview } from "./admin-overview";
import { db, fail } from "./supabase-cases";

export async function getAdminOverview(): Promise<AdminOverview> {
  const { data, error } = await db().rpc("admin_overview");
  if (error) fail("전체 진행 현황 읽기", error);
  return parseOverview(data);
}
