"use client";

import { useCallback, useEffect, useState } from "react";
import { listCases } from "@/lib/store/supabase-cases";
import type { ReviewCase, WeeklyConfirmed } from "@/lib/types";

// 내 검토 건 목록(DB). 읽는 동안 cases는 null, 실패하면 error에 위치·원인·힌트가 든 문장이 온다.
export function useMyCases() {
  const [cases, setCases] = useState<ReviewCase[] | null>(null);
  const [weekly, setWeekly] = useState<WeeklyConfirmed[]>([]);
  const [error, setError] = useState("");

  const reload = useCallback(() => {
    listCases()
      .then((result) => {
        setCases(result.cases);
        setWeekly(result.weekly);
        setError("");
      })
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : String(reason)));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { cases, weekly, error, reload };
}
