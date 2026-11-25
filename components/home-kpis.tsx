import Link from "next/link";
import type { ReactNode } from "react";
import type { VerdictCounts } from "@/lib/types";
import { totalOf } from "@/lib/mock-data";
import { CasesIcon, HalfIcon, QuestionIcon } from "./icons";

// 홈의 숫자 카드 3장(레퍼런스: 작은 이름, 오른쪽 위 아이콘 칸, 큰 숫자, 아래에 증감). 누르면 해당 검토 건 목록으로 간다.
function KpiCard({
  label,
  value,
  unit = "건",
  hint,
  trend,
  icon,
  href,
}: {
  label: string;
  value: number;
  unit?: string;
  hint: string;
  trend?: { text: string; good: boolean };
  icon: ReactNode;
  href: string;
}) {
  return (
    <Link href={href} className="card block p-4 transition-transform hover:-translate-y-0.5">
      <div className="flex items-start justify-between">
        <p className="text-[13px] text-muted">{label}</p>
        <span aria-hidden="true" className="grid h-9 w-9 place-items-center rounded-xl bg-accent-soft text-accent">
          {icon}
        </span>
      </div>
      <p className="num mt-2 text-[32px] font-bold leading-none tracking-tight">
        {value}
        <span className="ml-1 text-sm font-medium text-muted">{unit}</span>
      </p>
      <p className="mt-2.5 flex items-center gap-1.5 text-xs text-muted">
        {trend && (
          <span
            className="inline-flex items-center gap-0.5 font-semibold"
            style={{ color: trend.good ? "var(--ok-fg)" : "var(--missing-fg)" }}
          >
            <span aria-hidden="true">{trend.good ? "▲" : "▼"}</span>
            {trend.text}
          </span>
        )}
        {hint}
      </p>
    </Link>
  );
}

export function HomeKpis({ counts, pending, lastWeekConfirmed }: { counts: VerdictCounts; pending: number; lastWeekConfirmed: number }) {
  const total = totalOf(counts);
  const gaps = counts.partial + counts.missing;
  const gapShare = total === 0 ? 0 : Math.round((gaps / total) * 100);
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <KpiCard
        label="확정 대기"
        value={pending}
        hint="이번 주 확정 기준"
        trend={{ text: `${lastWeekConfirmed}건 확정`, good: true }}
        icon={<CasesIcon width={18} height={18} />}
        href="/reviews?status=pending"
      />
      <KpiCard
        label="빠진 곳(부분 검증·누락)"
        value={gaps}
        hint={`전체 요구의 ${gapShare}%`}
        icon={<HalfIcon width={18} height={18} />}
        href="/reviews?verdict=partial"
      />
      <KpiCard
        label="확인 필요"
        value={counts.needs_review}
        hint="연구원 판단이 필요해요"
        icon={<QuestionIcon width={18} height={18} />}
        href="/reviews?verdict=needs_review"
      />
    </div>
  );
}
