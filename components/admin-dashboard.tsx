"use client";

import type { AdminOverview } from "@/lib/store/admin-overview";
import { Card } from "./card";
import { DonutChart } from "./donut-chart";
import { LineChart } from "./line-chart";

// 관리자용 전체 진행 현황. 건수·퍼센트만 보여 주고, 검토 건 이름·문서·판정 원문은 보여 주지 않는다(IA·ERD: 남의 검토 건은 보지 않는다).
// 값은 DB 집계 함수(admin_overview)가 돌려준다. 함수가 아직 없거나 실패하면 가짜 숫자를 보이지 않고 이유를 알린다.
export function AdminDashboard({ overview, error }: { overview: AdminOverview | null; error: string }) {
  if (!overview) {
    return (
      <p
        role={error ? "alert" : "status"}
        className={`mt-5 rounded-lg px-3 py-3 text-[13px] ${error ? "bg-[var(--missing-bg)] text-[var(--missing-fg)]" : "bg-accent-soft text-accent"}`}
      >
        {error
          ? `전체 진행 현황을 불러오지 못했어요. DB에 관리자용 집계 함수(admin_overview)가 있는지 확인해 주세요. (${error})`
          : "전체 진행 현황을 불러오는 중…"}
      </p>
    );
  }

  const { requirements, cases } = overview;
  const percent = requirements.total === 0 ? 0 : Math.round((requirements.confirmed / requirements.total) * 100);
  const stages = [
    { label: "확정 완료", value: cases.finished, color: "var(--accent)" },
    { label: "확정 중", value: cases.inProgress, color: "var(--partial-bar, #e0a526)" },
    { label: "시작 전", value: cases.notStarted, color: "var(--line)" },
  ];

  return (
    <div className="mt-5 grid items-stretch gap-5 xl:grid-cols-[minmax(0,1fr)_340px]">
      <div className="flex flex-col gap-5">
        <Card title="전체 진행률">
          <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
            <p className="num text-[44px] font-bold leading-none tracking-tight">
              {percent}
              <span className="ml-0.5 text-xl font-medium text-muted">%</span>
            </p>
            <p className="pb-1 text-[13px] text-muted">
              요구사항 <span className="num font-semibold text-fg">{requirements.total}개</span> 중{" "}
              <span className="num font-semibold text-fg">{requirements.confirmed}개</span> 확정
            </p>
          </div>
          <div
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={percent}
            aria-label="전체 확정 진행률"
            className="mt-4 h-2.5 overflow-hidden rounded-full bg-line"
          >
            <div className="h-full rounded-full bg-accent" style={{ width: `${percent}%` }} />
          </div>
          <ul className="mt-5 grid gap-3 sm:grid-cols-3">
            {stages.map((stage) => (
              <li key={stage.label} className="rounded-xl bg-bg px-4 py-3">
                <p className="flex items-center gap-2 text-xs text-muted">
                  <span aria-hidden="true" className="h-2 w-2 rounded-full" style={{ background: stage.color }} />
                  {stage.label}
                </p>
                <p className="num mt-1 text-2xl font-bold">
                  {stage.value}
                  <span className="ml-1 text-sm font-medium text-muted">건</span>
                </p>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-muted">검토 건 {cases.total}건 기준이에요. 내용은 담당 연구원만 볼 수 있어요.</p>
        </Card>
        <Card title="주간 확정 추이" className="flex flex-1 flex-col">
          <LineChart weeks={overview.weekly} />
        </Card>
      </div>
      <Card title="전체 판정 분포">
        <DonutChart counts={overview.verdicts} linkable={false} />
      </Card>
    </div>
  );
}
