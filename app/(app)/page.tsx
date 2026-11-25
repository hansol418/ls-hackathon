import Link from "next/link";
import { CaseCards } from "@/components/case-cards";
import { Card } from "@/components/card";
import { DonutChart } from "@/components/donut-chart";
import { HomeKpis } from "@/components/home-kpis";
import { RoleHome } from "@/components/role-home";
import { LineChart } from "@/components/line-chart";
import { ConfirmProgress } from "@/components/progress-cards";
import { mockCases, mockWeekly, sumCounts, totalOf } from "@/lib/mock-data";

// HOME-01: 한눈에 보는 현황. 레퍼런스(RealEstate Pro 대시보드)의 구성: 인사말, 숫자 카드, 추이 곡선, 분포 도넛, 카드 목록(IA.md 5절).
function ResearcherHome() {
  const counts = sumCounts(mockCases);
  const pending = mockCases.reduce((sum, item) => sum + Math.max(totalOf(item.counts) - item.confirmed, 0), 0);
  const lastWeek = mockWeekly[mockWeekly.length - 1]?.confirmed ?? 0;

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-[28px] font-bold leading-tight tracking-tight">안녕하세요, 연구원님</h1>
          <p className="mt-1.5 text-[14px] text-muted">
            확정할 요구사항이 <span className="num font-semibold text-fg">{pending}건</span> 남았어요. 근거를 보고 하나씩 확정해요.
          </p>
        </div>
        <Link
          href="/reviews?status=pending"
          className="inline-flex h-11 items-center rounded-xl bg-accent px-5 text-[14px] font-semibold text-on-accent shadow-sm transition-opacity hover:opacity-90"
        >
          이어서 확정하기
        </Link>
      </div>

      <div className="grid items-stretch gap-5 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div className="flex flex-col gap-5">
          <HomeKpis counts={counts} pending={pending} lastWeekConfirmed={lastWeek} />
          <Card title="확정 추이" className="flex flex-1 flex-col" action={<ConfirmProgress cases={mockCases} compact />}>
            <LineChart weeks={mockWeekly} />
          </Card>
        </div>
        <Card title="판정 분포" className="flex flex-col">
          <div className="flex flex-1 flex-col justify-center">
            <DonutChart counts={counts} />
          </div>
          <p className="mt-3 text-xs text-muted">요구사항마다 확정 값이 있으면 그 값을, 없으면 AI·규칙 판정을 셉니다.</p>
        </Card>
      </div>

      <section className="mt-8" aria-label="내 검토 건">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[17px] font-bold tracking-tight">내 검토 건</h2>
          <Link href="/reviews" className="text-sm font-medium text-accent hover:underline">
            전체 보기
          </Link>
        </div>
        <CaseCards cases={mockCases} />
      </section>
    </>
  );
}

export default function HomePage() {
  return <RoleHome researcher={<ResearcherHome />} />;
}
