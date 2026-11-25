"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { APP_NAME, APP_TAGLINE } from "@/lib/app-name";
import { currentUser, type Me } from "@/lib/store/supabase-cases";
import { browserSupabase } from "@/lib/supabase-browser";
import type { Role } from "@/lib/types";
import { ChatWidget } from "./chat-widget";
import { AdminIcon, CasesIcon, CriteriaIcon, HistoryIcon, HomeIcon, LogoutIcon } from "./icons";
import { LogoMark } from "./logo";
import { MeProvider } from "./me-context";
import { RoleProvider } from "./role-context";
import { TopBar } from "./top-bar";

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

const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "홈", icon: <HomeIcon />, group: "업무" },
  { href: "/reviews", label: "검토 건", icon: <CasesIcon />, group: "업무", researcherOnly: true },
  { href: "/history", label: "확정 이력", icon: <HistoryIcon />, group: "업무", researcherOnly: true },
  { href: "/criteria", label: "판정 기준표", icon: <CriteriaIcon />, group: "기준" },
  { href: "/admin/members", label: "구성원", icon: <AdminIcon />, group: "관리" },
];

const COLLAPSE_KEY = "nav-collapsed";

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


function NavBadge({ value }: { value: number }) {
  return (
    <span aria-label={`${value}건`} className="num ml-auto rounded-full bg-accent px-2 py-0.5 text-[11px] font-semibold text-on-accent">
      {value}
    </span>
  );
}

function Sidebar({ role, collapsed, onCollapse }: { role: Role; collapsed: boolean; onCollapse: (next: boolean) => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const hideLabel = collapsed ? "sr-only" : "";

  async function logout() {
    await browserSupabase()?.auth.signOut();
    router.replace("/login");
  }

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
          <p className="text-[13px] font-semibold text-fg">일부 메뉴는 예시예요</p>
          <p className="mt-0.5 text-xs leading-relaxed text-muted">
            검토 건·확정 이력·판정 기준표·구성원은 실제 데이터예요. 일부 기능(구성원 초대 등)은 아직 지원하지 않아요.
          </p>
        </div>
      )}

      <div className={`flex items-center gap-2 border-t border-side-border pt-3 ${collapsed ? "flex-col" : ""}`}>
        <button
          type="button"
          onClick={logout}
          aria-label="로그아웃하기"
          title="로그아웃하기"
          className="flex h-10 flex-1 items-center gap-3 rounded-xl px-3 text-[14px] text-side-text hover:bg-bg"
        >
          <LogoutIcon />
          <span className={hideLabel}>로그아웃</span>
        </button>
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

export function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [me, setMe] = useState<Me | null>(null); // 로그인을 확인하기 전에는 본문을 그리지 않는다
  const router = useRouter();
  const role: Role = me?.role ?? "researcher";

  // 접힘은 화면이 뜬 뒤에 읽고(서버와 처음 모양을 같게), 로그인하지 않았으면 로그인 화면으로 보낸다.
  // 데이터는 RLS가 막으므로 이 확인은 길 안내용이다.
  useEffect(() => {
    /* eslint-disable react-hooks/set-state-in-effect */
    setCollapsed(readStored(COLLAPSE_KEY) === "1");
    /* eslint-enable react-hooks/set-state-in-effect */
    let alive = true;
    void currentUser().then((user) => {
      if (!alive) return;
      if (user) setMe(user);
      else router.replace("/login");
    });
    return () => {
      alive = false;
    };
  }, [router]);

  function applyCollapsed(next: boolean) {
    setCollapsed(next);
    writeStored(COLLAPSE_KEY, next ? "1" : "0");
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar role={role} collapsed={collapsed} onCollapse={applyCollapsed} />
      <div className="flex min-w-0 flex-1 flex-col">
        <main id="main" className="mx-auto w-full max-w-[1180px] flex-1 px-5 pb-24 pt-5 md:px-8 md:pb-8">
          {me ? (
            <MeProvider value={me}>
              <TopBar me={me} />
              <RoleProvider value={role}>{children}</RoleProvider>
            </MeProvider>
          ) : (
            <p className="py-16 text-center text-muted" role="status">로그인을 확인하는 중…</p>
          )}
        </main>
      </div>
      <TabBar role={role} />
      {/* 챗봇은 검토 건 내용을 인용하므로 연구원에게만 보인다. */}
      {me && role === "researcher" && <ChatWidget />}
    </div>
  );
}
