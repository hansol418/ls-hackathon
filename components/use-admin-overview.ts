"use client";

import { useEffect, useState } from "react";
import type { AdminOverview } from "@/lib/store/admin-overview";
import { getAdminOverview } from "@/lib/store/supabase-admin";

// 관리자 홈의 전체 진행 현황(건수만). 읽는 동안 overview는 null, 실패하면 error에 위치·원인·힌트가 든 문장이 온다.
export function useAdminOverview(): { overview: AdminOverview | null; error: string } {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    getAdminOverview()
      .then((result) => alive && setOverview(result))
      .catch((reason: unknown) => alive && setError(reason instanceof Error ? reason.message : String(reason)));
    return () => {
      alive = false;
    };
  }, []);

  return { overview, error };
}
