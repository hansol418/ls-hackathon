"use client";

import { mockCases, mockWeekly, sumCounts, totalOf } from "@/lib/mock-data";
import { Card } from "./card";
import { DonutChart } from "./donut-chart";
import { LineChart } from "./line-chart";

// 관리자용 전체 진행 현황. 숫자(집계)만 보여 주고, 검토 건 이름·문서·판정 원문은 보여 주지 않는다(IA·ERD: 남의 검토 건은 보지 않는다).
export function AdminDashboard() {
  const counts = sumCounts(mockCases);
  const total = totalOf(counts);
  const done = mockCases.reduce((sum, item) => sum + item.confirmed, 0);
  const percent = total === 0 ? 0 : Math.round((done / total) * 100);
  const finished = mockCases.filter(
    (item) => item.confirmed >= totalOf(item.counts),
  ).length;
  const started = mockCases.filter(
    (item) => item.confirmed > 0 && item.confirmed < totalOf(item.counts),
  ).length;
  const notStarted = mockCases.length - finished - started;
  const stages = [
    { label: "확정 완료", value: finished, color: "var(--accent)" },
    { label: "확정 중", value: started, color: "var(--partial-bar, #e0a526)" },
    { label: "시작 전", value: notStarted, color: "var(--line)" },
  ];

  return (
    <>
      <p className="mt-5 rounded-lg bg-accent-soft px-3 py-2 text-[13px] text-accent">
        아래 숫자와 그래프는 예시예요. 전체 집계는 관리자용 집계 기능이 생기면
        실제 값으로 바뀌어요(남의 검토 건 내용은 보이지 않아요).
      </p>
      <div className="mt-3 grid items-stretch gap-5 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div className="flex flex-col gap-5">
          <Card title="전체 진행률">
            <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
              <p className="num text-[44px] font-bold leading-none tracking-tight">
                {percent}
                <span className="ml-0.5 text-xl font-medium text-muted">%</span>
              </p>
              <p className="pb-1 text-[13px] text-muted">
                요구사항{" "}
                <span className="num font-semibold text-fg">{total}개</span> 중{" "}
                <span className="num font-semibold text-fg">{done}개</span> 확정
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
              <div
                className="h-full rounded-full bg-accent"
                style={{ width: `${percent}%` }}
              />
            </div>
            <ul className="mt-5 grid gap-3 sm:grid-cols-3">
              {stages.map((stage) => (
                <li key={stage.label} className="rounded-xl bg-bg px-4 py-3">
                  <p className="flex items-center gap-2 text-xs text-muted">
                    <span
                      aria-hidden="true"
                      className="h-2 w-2 rounded-full"
                      style={{ background: stage.color }}
                    />
                    {stage.label}
                  </p>
                  <p className="num mt-1 text-2xl font-bold">
                    {stage.value}
                    <span className="ml-1 text-sm font-medium text-muted">
                      건
                    </span>
                  </p>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-muted">
              검토 건 {mockCases.length}건 기준이에요. 내용은 담당 연구원만 볼
              수 있어요.
            </p>
          </Card>
          <Card title="주간 확정 추이" className="flex flex-1 flex-col">
            <LineChart weeks={mockWeekly} />
          </Card>
        </div>
        <Card title="전체 판정 분포">
          <DonutChart counts={counts} linkable={false} />
        </Card>
      </div>
    </>
  );
}
