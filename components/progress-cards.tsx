import type { ReviewCase } from "@/lib/types";
import { totalOf } from "@/lib/mock-data";

// 확정 진행: 제외되지 않은 요구사항 중 확정 이력이 있는 수(저장하지 않고 계산하는 값, ERD 6절).
export function ConfirmProgress({ cases, compact = false }: { cases: ReviewCase[]; compact?: boolean }) {
  const total = cases.reduce((sum, item) => sum + totalOf(item.counts), 0);
  const done = cases.reduce((sum, item) => sum + item.confirmed, 0);
  const percent = total === 0 ? 0 : Math.round((done / total) * 100);

  // 작게 쓸 때는 한 줄: 큰 퍼센트, 얇은 바, 건수
  if (compact) {
    return (
      <div className="flex items-center gap-3">
        <p className="num text-sm font-semibold">{percent}%</p>
        <div
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={percent}
          aria-label="확정 진행률"
          className="h-1.5 w-32 overflow-hidden rounded-full bg-line"
        >
          <div className="h-full rounded-full bg-accent" style={{ width: `${percent}%` }} />
        </div>
        <p className="num hidden text-xs text-muted sm:block">
          확정 {done}건 · 대기 {Math.max(total - done, 0)}건
        </p>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-end justify-between">
        <p className="num text-[28px] font-semibold leading-none">
          {percent}
          <span className="ml-0.5 text-base font-normal text-muted">%</span>
        </p>
        <p className="num text-sm text-muted">
          확정 {done}건 · 대기 {Math.max(total - done, 0)}건
        </p>
      </div>
      <div
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        aria-label="확정 진행률"
        className="mt-3 h-2 overflow-hidden rounded-full bg-line"
      >
        <div className="h-full rounded-full bg-accent" style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}
