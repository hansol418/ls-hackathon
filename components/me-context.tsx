"use client";

import { createContext, useContext } from "react";
import type { Me } from "@/lib/store/supabase-cases";

// 로그인한 사람(이름·역할·id). 앱 틀(AppShell)이 로그인을 확인한 뒤에만 본문을 그리므로 본문 안에서는 늘 있다.
const MeContext = createContext<Me | null>(null);

export const MeProvider = MeContext.Provider;

export function useMe(): Me {
  const me = useContext(MeContext);
  if (!me) throw new Error("로그인 정보 없이 앱 화면을 그렸어요. AppShell 안에서만 useMe를 써 주세요.");
  return me;
}
