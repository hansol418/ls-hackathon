import Link from "next/link";
import { Card, PageHeader } from "@/components/card";
import { CaseTable } from "@/components/case-table";
import { DonutChart } from "@/components/donut-chart";
import { PlusIcon } from "@/components/icons";
import { ConfirmProgress, WeeklyTrend } from "@/components/progress-cards";
import { mockCases, mockWeekly, sumCounts } from "@/lib/mock-data";

// HOME-01: 한눈에 보는 현황. 판정 도넛, 확정 진행, 주간 추이, 검토 건 목록(IA.md 5절).
export default function HomePage() {
  const counts = sumCounts(mockCases);

  return (
    <>
      <PageHeader
        title="홈"
        description="내 검토 건의 판정 현황과 확정 진행을 한눈에 봅니다."
        action={
          <Link
            href="/reviews?new=1"
            className="inline-flex h-10 items-center gap-1.5 rounded-md bg-accent px-4 font-medium text-on-accent hover:opacity-90"
          >
            <PlusIcon width={16} height={16} />새 검토 건
          </Link>
        }
      />

      <div className="grid gap-4 lg:grid-cols-5">
        <div className="lg:col-span-3">
          <Card title="판정 현황">
            <DonutChart counts={counts} />
            <p className="mt-3 text-xs text-muted">
              요구사항마다 확정 값이 있으면 그 값을, 없으면 AI·규칙 판정을 셉니다.
            </p>
          </Card>
        </div>
        <div className="space-y-4 lg:col-span-2">
          <Card title="확정 진행">
            <ConfirmProgress cases={mockCases} />
          </Card>
          <Card title="주간 확정 건수">
            <WeeklyTrend weeks={mockWeekly} />
          </Card>
        </div>
      </div>

      <div className="mt-6">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-[15px] font-semibold">검토 건</h2>
          <Link href="/reviews" className="text-sm text-accent hover:underline">
            전체 보기
          </Link>
        </div>
        <CaseTable cases={mockCases} />
      </div>
    </>
  );
}
