"use client";

import { useEffect, useState } from "react";

// DB에서 한 번 읽어 오는 화면용. 읽는 동안 value는 null, 실패하면 error에 위치·원인·힌트가 든 문장이 온다.
export function useLoaded<T>(load: () => Promise<T>) {
  const [value, setValue] = useState<T | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let alive = true;
    load()
      .then((next) => alive && setValue(next))
      .catch((reason: unknown) => alive && setError(reason instanceof Error ? reason.message : String(reason)));
    return () => {
      alive = false;
    };
  }, [load]);
  return { value, error };
}
