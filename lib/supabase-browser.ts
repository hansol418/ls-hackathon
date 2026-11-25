"use client";

import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";

// 브라우저용 Supabase 연결(로그인 세션 읽기). 공개 주소와 publishable 키만 쓴다. secret 키는 서버(엔진)에만 있다.
// 로그인 화면(원준)도 이 연결을 같이 쓰면 세션이 한 곳(쿠키)에 모인다.
let client: SupabaseClient | null | undefined;

export function browserSupabase(): SupabaseClient | null {
  if (client !== undefined) return client;
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
  client = url && key ? createBrowserClient(url, key) : null;
  return client;
}

export type TokenResult = { ok: true; token: string } | { ok: false; message: string };

export async function currentAccessToken(): Promise<TokenResult> {
  const supabase = browserSupabase();
  if (!supabase) {
    return {
      ok: false,
      message: "로그인 설정이 없어 질문할 수 없어요(NEXT_PUBLIC_SUPABASE_URL·NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY). 관리자에게 알려 주세요.",
    };
  }
  const { data, error } = await supabase.auth.getSession();
  const token = data.session?.access_token;
  if (error || !token) return { ok: false, message: "로그인한 뒤 질문할 수 있어요. 로그인하고 다시 물어 주세요." };
  return { ok: true, token };
}
