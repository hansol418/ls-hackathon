"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { getAdminOverview, listCriteria } from "@/lib/store/supabase-admin";
import { AdminIcon, CriteriaIcon, HistoryIcon } from "./icons";
import { AdminDashboard } from "./admin-dashboard";
import { useRole } from "./role-context";
import { useLoaded } from "./use-loaded";

// 홈은 역할마다 다르다(IA: 관리자는 시스템 관리자라 남의 검토 건·문서·판정을 보지 않는다).
// 연구원은 자기 검토 건의 현황을, 관리자는 구성원과 판정 기준표 현황을 본다.
function AdminStat({ label, value, hint, icon, href }: { label: string; value: string; hint: string; icon: ReactNode; href: string }) {
  return (
    <Link href={href} className="card block p-4 transition-transform hover:-translate-y-0.5">
      <div className="flex items-start justify-between">
        <p className="text-[13px] text-muted">{label}</p>
        <span aria-hidden="true" className="grid h-9 w-9 place-items-center rounded-xl bg-accent-soft text-accent">
          {icon}
        </span>
      </div>
      <p className="num mt-2 text-[32px] font-bold leading-none tracking-tight">{value}</p>
      <p className="mt-2.5 text-xs text-muted">{hint}</p>
    </Link>
  );
}

function AdminHome() {
  const { data: criteria } = useLoaded(listCriteria);
  const { data: overview, error } = useLoaded(getAdminOverview);
  const members = overview?.members;
  const shown = (value: number | undefined) => (value === undefined ? "-" : `${value}명`);
  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-[28px] font-bold leading-tight tracking-tight">안녕하세요, 관리자님</h1>
          <p className="mt-1.5 text-[14px] text-muted">구성원과 판정 기준표를 관리해요. 다른 사람의 검토 건과 문서는 볼 수 없어요.</p>
        </div>
        <Link
          href="/admin/members"
          className="inline-flex h-11 items-center rounded-xl bg-accent px-5 text-[14px] font-semibold text-on-accent shadow-sm transition-opacity hover:opacity-90"
        >
          구성원 관리
        </Link>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <AdminStat label="사용 중인 구성원" value={shown(members?.active)} hint="로그인할 수 있어요" icon={<AdminIcon width={18} height={18} />} href="/admin/members" />
        <AdminStat label="연구원" value={shown(members?.researcher)} hint="자기 검토 건만 볼 수 있어요" icon={<HistoryIcon width={18} height={18} />} href="/admin/members" />
        <AdminStat label="관리자" value={shown(members?.admin)} hint={members ? `비활성 ${members.inactive}명 · 확정 이력은 그대로 남아요` : "불러오는 중…"} icon={<AdminIcon width={18} height={18} />} href="/admin/members" />
        <AdminStat
          label="판정 기준표"
          value={criteria?.[0]?.version.split("-")[0] ?? "-"}
          hint={criteria ? `${criteria.length}행 · 읽기 전용` : "불러오는 중…"}
          icon={<CriteriaIcon width={18} height={18} />}
          href="/criteria"
        />
      </div>
      <AdminDashboard overview={overview ?? null} error={error} />
    </>
  );
}

export function RoleHome({ researcher }: { researcher: ReactNode }) {
  const role = useRole();
  return role === "admin" ? <AdminHome /> : <>{researcher}</>;
}
