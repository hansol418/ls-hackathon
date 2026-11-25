import type { TestEvidence } from "@/lib/types";
import { HighlightedQuote } from "./evidence-parts";

const RESULT_LABEL: Record<TestEvidence["result"], string> = {
  pass: "합",
  fail: "불",
  not_recorded: "기록 없음",
};

// 짝 시험 행마다 번호·합·불·원문·덮은 조건을 따로 보인다. "합"은 그 행 자신의 판정 기준에 대한 합격이지
// 요구 값을 덮었다는 뜻이 아니므로, 덮은 조건은 별도 줄(covers)로 적는다.
export function TestEvidenceList({ rows, note }: { rows?: TestEvidence[]; note?: string }) {
  if (!rows || rows.length === 0) {
    return <p className="rounded-md bg-bg p-3 text-muted">{note ?? "시험 원문이 없어요."}</p>;
  }
  return (
    <div className="space-y-3">
      {rows.length > 1 && (
        <p className="text-xs text-muted">짝 시험 {rows.length}행. 행마다 자기 몫의 조건만 덮어요.</p>
      )}
      {rows.map((row) => (
        <div key={`${row.testId}-${row.where}`} className="space-y-1">
          <p className="flex flex-wrap items-center gap-2 text-xs text-muted">
            <span className="num font-medium text-fg">{row.testId}</span>
            <span>
              {row.doc} {row.where}
            </span>
            <span className="rounded border border-line px-1.5">합·불: {RESULT_LABEL[row.result]}</span>
          </p>
          <HighlightedQuote quote={row.quote} marks={row.marks} />
          {row.covers && <p className="text-[13px]">이 행이 덮은 조건: {row.covers}</p>}
        </div>
      ))}
    </div>
  );
}
