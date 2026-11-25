"use client";

import { useEffect, useState } from "react";

// 한 번 읽어 오는 화면용. 읽는 동안 data는 null, 실패하면 error에 위치·원인·힌트가 든 문장이 온다.
export function useFetched<T>(load: () => Promise<T>): { data: T | null; error: string } {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    load()
      .then((result) => alive && setData(result))
      .catch((reason: unknown) => alive && setError(reason instanceof Error ? reason.message : String(reason)));
    return () => {
      alive = false;
    };
  }, [load]);

  return { data, error };
}
