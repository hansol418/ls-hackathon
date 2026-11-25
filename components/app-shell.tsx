"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { APP_NAME, APP_TAGLINE } from "@/lib/app-name";
import { mockCases, totalOf } from "@/lib/mock-data";
import type { Role } from "@/lib/types";
import { ChatWidget } from "./chat-widget";
import { AdminIcon, CasesIcon, CriteriaIcon, HistoryIcon, HomeIcon, LogoutIcon, SearchIcon } from "./icons";
import { LogoMark } from "./logo";
import { RoleProvider } from "./role-context";

// 레퍼런스(Dribbble "RealEstate Pro" 대시보드)의 틀: 하얀 왼쪽 메뉴(묶음 제목, 연한 선택 줄), 위쪽에 검색과 사용자,
// 본문은 아주 옅은 바탕에 흰 카드. 메뉴 항목은 docs/IA.md 3절 메뉴구조도와 같다.
interface NavItem {
  href: string;
  label: string;
  icon: ReactNode;
  group: "업무" | "기준" | "관리";
  badge?: number;
  researcherOnly?: boolean; // 검토 건·확정 이력은 연구원 전용(IA: 관리자는 남의 검토 건을 보지 않는다)
}

const GROUPS = ["업무", "기준", "관리"] as const;
const PENDING = mockCases.reduce((sum, item) => sum + Math.max(totalOf(item.counts) - item.confirmed, 0), 0);

const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "홈", icon: <HomeIcon />, group: "업무" },
  { href: "/reviews", label: "검토 건", icon: <CasesIcon />, group: "업무", badge: PENDING, researcherOnly: true },
  { href: "/history", label: "확정 이력", icon: <HistoryIcon />, group: "업무", researcherOnly: true },
  { href: "/criteria", label: "판정 기준표", icon: <CriteriaIcon />, group: "기준" },
  { href: "/admin/members", label: "구성원", icon: <AdminIcon />, group: "관리" },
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

const ROLE_LABEL: Record<Role, string> = { researcher: "연구원", admin: "관리자" };

function NavBadge({ value }: { value: number }) {
  return (
    <span aria-label={`${value}건`} className="num ml-auto rounded-full bg-accent px-2 py-0.5 text-[11px] font-semibold text-on-accent">
      {value}
    </span>
  );
}

function Sidebar({ role, collapsed, onCollapse }: { role: Role; collapsed: boolean; onCollapse: (next: boolean) => void }) {
  const pathname = usePathname();
  const hideLabel = collapsed ? "sr-only" : "";

  return (
    <aside
      aria-label="주 메뉴"
      className={`sticky top-0 hidden h-screen shrink-0 flex-col border-r border-side-border bg-side-bg p-4 text-side-text transition-[width] duration-150 md:flex ${
        collapsed ? "w-[76px]" : "w-[252px]"
      }`}
    >
      <div className={`mb-4 flex items-center gap-2.5 px-1 pt-1 ${collapsed ? "justify-center" : ""}`}>
        <LogoMark size={36} />
        <div className={`min-w-0 leading-tight ${collapsed ? "hidden" : ""}`}>
          <strong className="block text-[18px] font-bold tracking-tight text-fg">{APP_NAME}</strong>
          <small className="block truncate text-[11px] text-side-muted">{APP_TAGLINE}</small>
        </div>
      </div>

      <nav className="min-h-0 flex-1 overflow-y-auto">
        {GROUPS.map((group) => {
          const items = NAV_ITEMS.filter(
            (item) => item.group === group && (group !== "관리" || role === "admin") && !(item.researcherOnly && role === "admin"),
          );
          if (items.length === 0) return null;
          return (
            <section key={group} className="mb-3">
              <h2
                className={`px-3 pb-1.5 pt-2 text-[11px] font-semibold tracking-[0.06em] text-side-muted ${
                  collapsed ? "hidden" : ""
                }`}
              >
                {group}
              </h2>
              <div className="space-y-1">
                {items.map((item) => {
                  const active = isActive(pathname, item.href);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      title={collapsed ? item.label : undefined}
                      aria-current={active ? "page" : undefined}
                      className={`flex min-h-10 items-center gap-3 rounded-xl px-3 py-2 text-[14px] transition-colors ${
                        collapsed ? "justify-center px-0" : ""
                      } ${
                        active
                          ? "bg-side-active font-semibold text-accent"
                          : "text-side-text hover:bg-bg"
                      }`}
                    >
                      <span className="shrink-0">{item.icon}</span>
                      <span className={`truncate ${hideLabel}`}>{item.label}</span>
                      {item.badge && !collapsed ? <NavBadge value={item.badge} /> : null}
                    </Link>
                  );
                })}
              </div>
            </section>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="mb-3 rounded-2xl bg-accent-soft p-3.5">
          <p className="text-[13px] font-semibold text-fg">예시 데이터예요</p>
          <p className="mt-0.5 text-xs leading-relaxed text-muted">
            지금 보이는 판정과 시험 결과는 합성한 예시이고 실제 문서가 아니에요.
          </p>
        </div>
      )}

      <div className={`flex items-center gap-2 border-t border-side-border pt-3 ${collapsed ? "flex-col" : ""}`}>
        <Link
          href="/login"
          aria-label="로그아웃하기"
          title="로그아웃하기"
          className="flex h-10 flex-1 items-center gap-3 rounded-xl px-3 text-[14px] text-side-text hover:bg-bg"
        >
          <LogoutIcon />
          <span className={hideLabel}>로그아웃</span>
        </Link>
      </div>

      {/* 메뉴와 본문의 경계에 붙은 가는 세로 막대로 접고 편다(끌어서 접는 방식은 쓰지 않는다). */}
      <button
        type="button"
        onClick={() => onCollapse(!collapsed)}
        aria-expanded={!collapsed}
        aria-label={collapsed ? "메뉴 펼치기" : "메뉴 접기"}
        title={collapsed ? "메뉴 펼치기" : "메뉴 접기"}
        className="group/toggle absolute right-[-3px] top-1/2 z-10 flex h-32 w-[5px] -translate-y-1/2 items-center justify-center rounded-full bg-line hover:bg-accent"
      >
        <span className="sr-only">{collapsed ? "메뉴 펼치기" : "메뉴 접기"}</span>
      </button>
    </aside>
  );
}

// 좁은 화면(폰)에서는 왼쪽 메뉴 대신 아래 메뉴를 쓴다.
function TabBar({ role }: { role: Role }) {
  const pathname = usePathname();
  const items = NAV_ITEMS.filter(
    (item) => (item.group !== "관리" || role === "admin") && !(item.researcherOnly && role === "admin"),
  );
  return (
    <nav
      aria-label="하단 메뉴"
      className="fixed inset-x-0 bottom-0 z-30 flex border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
    >
      {items.map((item) => {
        const active = isActive(pathname, item.href);
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={`flex flex-1 flex-col items-center gap-0.5 px-1 py-2 text-[11px] ${
              active ? "font-semibold text-accent" : "text-muted"
            }`}
          >
            {item.icon}
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

// 맨 위 줄(레퍼런스): 왼쪽에 검색, 오른쪽에 사용자. 사용자 칸의 선택은 예시 화면에서 역할을 바꿔 보는 용도다(로그인이 붙으면 지운다).
function TopBar({ role, onRole }: { role: Role; onRole: (next: Role) => void }) {
  const router = useRouter();
  const [query, setQuery] = useState("");

  function search(event: FormEvent) {
    event.preventDefault();
    const text = query.trim();
    router.push(text ? `/reviews?q=${encodeURIComponent(text)}` : "/reviews");
  }

  return (
    <header className="mb-6 flex items-center justify-between gap-3">
      {role === "researcher" ? (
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
      <label className="flex shrink-0 items-center gap-2.5 rounded-xl border border-line bg-surface py-1 pl-1.5 pr-2">
        <span
          aria-hidden="true"
          className="grid h-8 w-8 place-items-center rounded-full bg-accent-soft text-[13px] font-bold text-accent"
        >
          {ROLE_LABEL[role].slice(0, 1)}
        </span>
        <span className="hidden text-xs leading-tight sm:block">
          <strong className="block text-[13px] text-fg">{ROLE_LABEL[role]} 예시</strong>
          <span className="text-muted">보기 역할</span>
        </span>
        <select
          value={role}
          onChange={(event) => onRole(event.target.value as Role)}
          aria-label="보기 역할"
          className="h-8 cursor-pointer rounded-lg bg-transparent text-xs text-muted outline-none"
        >
          <option value="researcher">연구원</option>
          <option value="admin">관리자</option>
        </select>
      </label>
    </header>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [role, setRole] = useState<Role>("researcher");
  const [loaded, setLoaded] = useState(false); // 저장된 역할을 읽기 전에는 본문을 그리지 않는다(역할이 바뀔 때 깜빡이지 않게)

  // 저장된 접힘·역할은 화면이 뜬 뒤에 읽는다(서버와 처음 모양을 같게 맞추려는 것).
  useEffect(() => {
    /* eslint-disable react-hooks/set-state-in-effect */
    setCollapsed(readStored(COLLAPSE_KEY) === "1");
    setRole(readStored(ROLE_KEY) === "admin" ? "admin" : "researcher");
    setLoaded(true);
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);

  function applyCollapsed(next: boolean) {
    setCollapsed(next);
    writeStored(COLLAPSE_KEY, next ? "1" : "0");
  }

  function changeRole(next: Role) {
    setRole(next);
    writeStored(ROLE_KEY, next);
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar role={role} collapsed={collapsed} onCollapse={applyCollapsed} />
      <div className="flex min-w-0 flex-1 flex-col">
        <main id="main" className="mx-auto w-full max-w-[1180px] flex-1 px-5 pb-24 pt-5 md:px-8 md:pb-8">
          {loaded && (
            <>
              <TopBar role={role} onRole={changeRole} />
              <RoleProvider value={role}>{children}</RoleProvider>
            </>
          )}
        </main>
      </div>
      <TabBar role={role} />
      {/* 챗봇은 검토 건 내용을 인용하므로 연구원에게만 보인다. */}
      {role === "researcher" && <ChatWidget />}
    </div>
  );
}
