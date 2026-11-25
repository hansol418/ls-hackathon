"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import type { Me } from "@/lib/store/supabase-cases";
import { browserSupabase } from "@/lib/supabase-browser";
import { LogoutIcon, SearchIcon } from "./icons";

const ROLE_LABEL = { researcher: "연구원", admin: "관리자" } as const;

// 맨 위 줄: 왼쪽에 검토 건 찾기(연구원), 오른쪽에 로그인한 사람.
export function TopBar({ me }: { me: Me }) {
  const router = useRouter();
  const [query, setQuery] = useState("");

  function search(event: FormEvent) {
    event.preventDefault();
    const text = query.trim();
    router.push(text ? `/reviews?q=${encodeURIComponent(text)}` : "/reviews");
  }

  // 폰에서는 왼쪽 메뉴가 없어 로그아웃 자리가 여기뿐이다(넓은 화면은 왼쪽 메뉴에 있다).
  async function logout() {
    await browserSupabase()?.auth.signOut();
    router.replace("/login");
  }

  return (
    <header className="mb-6 flex items-center justify-between gap-3">
      {me.role === "researcher" ? (
        <form onSubmit={search} role="search" className="relative w-full max-w-sm">
          <SearchIcon width={16} height={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="검토 건 이름으로 찾기"
            aria-label="검토 건 찾기"
            className="h-11 w-full rounded-xl border border-line bg-surface pl-10 pr-3 text-[13px] outline-none transition-colors placeholder:text-muted/70 focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </form>
      ) : (
        <span />
      )}
      <div className="flex shrink-0 items-center gap-2.5 rounded-xl border border-line bg-surface py-1 pl-1.5 pr-3">
        <span aria-hidden="true" className="grid h-8 w-8 place-items-center rounded-full bg-accent-soft text-[13px] font-bold text-accent">
          {me.displayName.slice(0, 1)}
        </span>
        <span className="text-xs leading-tight">
          <strong className="block max-w-[10rem] truncate text-[13px] text-fg">{me.displayName}</strong>
          <span className="text-muted">{ROLE_LABEL[me.role]}</span>
        </span>
        <button
          type="button"
          onClick={logout}
          aria-label="로그아웃하기"
          title="로그아웃하기"
          className="-mr-2 ml-1 grid h-10 w-10 place-items-center rounded-lg text-muted hover:bg-bg md:hidden"
        >
          <LogoutIcon />
        </button>
      </div>
    </header>
  );
}
