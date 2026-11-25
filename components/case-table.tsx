import Link from "next/link";
import type { ReviewCase } from "@/lib/types";
import { totalOf } from "@/lib/mock-data";
import { KindBadge, VerdictBar } from "./verdict";

// 홈과 검토 건 목록이 같이 쓰는 표. 데이터가 없어도 표의 틀은 그대로 보인다.
export function CaseTable({ cases }: { cases: ReviewCase[] }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-line bg-surface">
      <table className="w-full min-w-[720px] border-collapse text-[13px]">
        <thead>
          <tr className="border-b border-line text-left text-xs text-muted">
            <th className="h-10 px-4 font-medium">검토 건</th>
            <th className="h-10 px-4 font-medium">종류</th>
            <th className="h-10 px-4 font-medium">기반 제품</th>
            <th className="h-10 w-48 px-4 font-medium">판정 분포</th>
            <th className="h-10 px-4 text-right font-medium">확정</th>
            <th className="h-10 px-4 font-medium">갱신일</th>
          </tr>
        </thead>
        <tbody>
          {cases.length === 0 && (
            <tr>
              <td colSpan={6} className="h-24 px-4 text-center text-muted">
                아직 검토 건이 없어요. &quot;새 검토 건&quot;으로 시작해 보세요.
              </td>
            </tr>
          )}
          {cases.map((item) => {
            const total = totalOf(item.counts);
            return (
              <tr key={item.id} className="border-b border-line last:border-b-0 hover:bg-accent-soft">
                <td className="h-10 px-4">
                  <Link href={`/reviews/${item.id}`} className="font-medium text-accent hover:underline">
                    {item.title}
                  </Link>
                </td>
                <td className="h-10 px-4">
                  <KindBadge kind={item.kind} />
                </td>
                <td className="h-10 px-4 text-muted">{item.baseProduct ?? "-"}</td>
                <td className="h-10 px-4">
                  <VerdictBar counts={item.counts} />
                </td>
                <td className="num h-10 px-4 text-right">
                  {total === 0 ? "-" : `${item.confirmed} / ${total}`}
                </td>
                <td className="num h-10 px-4 text-muted">{item.updatedAt}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
