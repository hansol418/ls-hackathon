"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense, useEffect, useState, type ReactNode } from "react";
import type { Role } from "@/lib/types";
import { ChatPanel } from "./chat-panel";
import { RoleProvider } from "./role-context";
import {
  AdminIcon,
  CasesIcon,
  ChevronLeftIcon,
  CriteriaIcon,
  HistoryIcon,
  HomeIcon,
  MenuIcon,
} from "./icons";

interface NavItem {
  href: string;
  label: string;
  icon: ReactNode;
  adminOnly?: boolean;
}

// 메뉴는 docs/IA.md 3절 메뉴구조도와 같다. 관리는 관리자에게만 보인다.
const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "홈", icon: <HomeIcon /> },
  { href: "/reviews", label: "검토 건", icon: <CasesIcon /> },
  { href: "/history", label: "확정 이력", icon: <HistoryIcon /> },
  { href: "/criteria", label: "판정 기준표", icon: <CriteriaIcon /> },
  { href: "/admin/members", label: "관리", icon: <AdminIcon />, adminOnly: true },
];

const COLLAPSE_KEY = "nav-collapsed";
const ROLE_KEY = "demo-role";

function readStored(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null; // 저장소를 못 쓰는 환경(비공개 창 등)에서도 화면은 그대로 동작한다
  }
}

function writeStored(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* 저장하지 못해도 화면은 동작한다 */
  }
}

function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

function Sidebar({
  role,
  collapsed,
  mobileOpen,
  onToggle,
  onNavigate,
}: {
  role: Role;
  collapsed: boolean;
  mobileOpen: boolean;
  onToggle: () => void;
  onNavigate: () => void;
}) {
  const pathname = usePathname();
  const items = NAV_ITEMS.filter((item) => !item.adminOnly || role === "admin");

  return (
    <aside
      className={`fixed inset-y-0 left-0 z-30 flex flex-col border-r border-line bg-surface transition-[width,transform] md:static md:translate-x-0 ${
        mobileOpen ? "translate-x-0" : "-translate-x-full"
      } ${collapsed ? "w-56 md:w-14" : "w-56"}`}
    >
      <div className="flex h-14 items-center gap-2 border-b border-line px-4">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-accent text-xs font-bold text-on-accent">
          검
        </span>
        <span className={`truncate font-semibold ${collapsed ? "md:hidden" : ""}`}>요구↔시험 대조</span>
      </div>

      {/* 접기 버튼은 메뉴 맨 위에 둔다(아래쪽은 개발 중 안내 표시와 겹치고, 눈에 잘 띄지도 않는다). */}
      <button
        type="button"
        onClick={onToggle}
        aria-label={collapsed ? "메뉴 펼치기" : "메뉴 접기"}
        className="mx-2 mt-2 hidden h-10 items-center gap-3 rounded-md px-3 text-muted hover:bg-bg hover:text-fg md:flex"
      >
        <ChevronLeftIcon className={`shrink-0 transition-transform ${collapsed ? "rotate-180" : ""}`} />
        <span className={collapsed ? "sr-only" : ""}>메뉴 접기</span>
      </button>

      <nav aria-label="주 메뉴" className="flex-1 space-y-1 p-2">
        {items.map((item) => {
          const active = isActive(pathname, item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              title={collapsed ? item.label : undefined}
              aria-current={active ? "page" : undefined}
              onClick={onNavigate}
              className={`flex h-10 items-center gap-3 rounded-md px-3 ${
                active ? "bg-accent-soft font-medium text-accent" : "text-muted hover:bg-bg hover:text-fg"
              }`}
            >
              <span className="shrink-0">{item.icon}</span>
              <span className={`truncate ${collapsed ? "md:sr-only" : ""}`}>{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [role, setRole] = useState<Role>("researcher");
  const [chatOpen, setChatOpen] = useState(false);

  // 저장된 접힘·역할은 화면이 뜬 뒤에 읽는다(서버와 처음 모양을 같게 맞추려는 것).
  useEffect(() => {
    /* eslint-disable react-hooks/set-state-in-effect */
    setCollapsed(readStored(COLLAPSE_KEY) === "1");
    setRole(readStored(ROLE_KEY) === "admin" ? "admin" : "researcher");
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);

  function toggleCollapsed() {
    setCollapsed((prev) => {
      writeStored(COLLAPSE_KEY, prev ? "0" : "1");
      return !prev;
    });
  }

  function changeRole(next: Role) {
    setRole(next);
    writeStored(ROLE_KEY, next);
  }

  return (
    <div className="flex min-h-screen">
      <Suspense fallback={<div className="hidden w-14 border-r border-line bg-surface md:block" />}>
        <Sidebar
          role={role}
          collapsed={collapsed}
          mobileOpen={mobileOpen}
          onToggle={toggleCollapsed}
          onNavigate={() => setMobileOpen(false)}
        />
      </Suspense>
      {mobileOpen && (
        <button
          type="button"
          aria-label="메뉴 닫기"
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-20 bg-slate-900/50 md:hidden"
        />
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between gap-3 border-b border-line bg-surface px-4">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="메뉴 열기"
            className="flex h-10 w-10 items-center justify-center rounded-md text-muted hover:bg-bg md:hidden"
          >
            <MenuIcon />
          </button>
          <p className="hidden text-xs text-muted sm:block">
            화면 뼈대 · 예시 데이터입니다(실제 시험 결과가 아니에요)
          </p>
          <div className="ml-auto flex items-center gap-3">
            <button
              type="button"
              onClick={() => setChatOpen((open) => !open)}
              aria-pressed={chatOpen}
              className="h-9 rounded-md border border-line px-3 text-sm hover:bg-bg"
            >
              챗봇
            </button>
            <label className="flex items-center gap-2 text-xs text-muted">
              보기 역할
              <select
                value={role}
                onChange={(event) => changeRole(event.target.value as Role)}
                className="h-9 rounded-md border border-line bg-surface px-2 text-sm text-fg"
              >
                <option value="researcher">연구원</option>
                <option value="admin">관리자</option>
              </select>
            </label>
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
          <RoleProvider value={role}>{children}</RoleProvider>
        </main>
      </div>

      {chatOpen && (
        <aside
          aria-label="챗봇"
          className="fixed inset-y-0 right-0 z-30 flex w-[min(92vw,380px)] flex-col border-l border-line bg-surface"
        >
          <div className="flex h-14 items-center justify-between border-b border-line px-4">
            <h2 className="font-semibold">챗봇</h2>
            <button onClick={() => setChatOpen(false)} aria-label="챗봇 닫기" className="h-9 rounded-md px-2 text-muted hover:bg-bg">
              닫기
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-4">
            <ChatPanel />
          </div>
        </aside>
      )}
    </div>
  );
}
