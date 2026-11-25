import Link from "next/link";
import type { ReviewCase } from "@/lib/types";
import { totalOf } from "@/lib/mock-data";
import { KindBadge, VerdictBar } from "./verdict";

// 홈의 "내 검토 건"을 카드로 보여 준다(레퍼런스의 Featured Properties 카드처럼 한 줄에 몇 장). 목록 화면에는 표를 그대로 쓴다.
export function CaseCards({ cases }: { cases: ReviewCase[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {cases.map((item) => {
        const total = totalOf(item.counts);
        const percent = total === 0 ? 0 : Math.round((item.confirmed / total) * 100);
        return (
          <li key={item.id}>
            <Link href={`/reviews/${item.id}`} className="card block h-full p-4 transition-transform hover:-translate-y-0.5">
              <div className="flex items-center justify-between gap-2">
                <KindBadge kind={item.kind} />
                <span className="num text-xs text-muted">{item.updatedAt}</span>
              </div>
              <p className="mt-3 text-[15px] font-semibold leading-snug">{item.title}</p>
              <p className="mt-0.5 min-h-5 truncate text-xs text-muted">{item.baseProduct ?? "같은 프로젝트의 시험 문서"}</p>
              <div className="mt-4">
                <VerdictBar counts={item.counts} />
              </div>
              <div className="mt-2.5 flex items-center justify-between text-xs">
                <span className="text-muted">요구 {total}개</span>
                <span className="num font-medium">
                  확정 {item.confirmed}/{total} · {percent}%
                </span>
              </div>
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
