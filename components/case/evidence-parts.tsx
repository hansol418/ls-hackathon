import type { BulkExcludeReason, Reason } from "@/lib/types";
import { BULK_EXCLUDE_LABEL, REASON_LABEL } from "@/lib/case-state";

// 이유 칩: 부분 검증·확인 필요의 이유를 짧은 말로 보여 준다.
export function ReasonChips({ reasons }: { reasons: Reason[] }) {
  if (reasons.length === 0) return null;
  return (
    <span className="inline-flex flex-wrap gap-1">
      {reasons.map((reason) => (
        <span key={reason} className="whitespace-nowrap rounded border border-line px-1.5 py-0.5 text-[11px] text-muted">
          {REASON_LABEL[reason]}
        </span>
      ))}
    </span>
  );
}

export function BulkExcludeNote({ reasons }: { reasons: BulkExcludeReason[] }) {
  if (reasons.length === 0) return null;
  return (
    <span className="text-[11px] text-muted">
      일괄 확정 제외: {reasons.map((reason) => BULK_EXCLUDE_LABEL[reason]).join(", ")}
    </span>
  );
}

// 원문 문장 안에서 비교한 조건만 굵게 보여 준다(문서 모양 그대로, 조건 위치만 강조).
export function HighlightedQuote({ quote, marks }: { quote: string; marks: string[] }) {
  const ranges: Array<[number, number]> = [];
  for (const mark of marks) {
    const start = quote.indexOf(mark);
    if (start >= 0) ranges.push([start, start + mark.length]);
  }
  ranges.sort((a, b) => a[0] - b[0]);

  const parts: Array<{ text: string; bold: boolean }> = [];
  let cursor = 0;
  for (const [start, end] of ranges) {
    if (start < cursor) continue;
    if (start > cursor) parts.push({ text: quote.slice(cursor, start), bold: false });
    parts.push({ text: quote.slice(start, end), bold: true });
    cursor = end;
  }
  if (cursor < quote.length) parts.push({ text: quote.slice(cursor), bold: false });

  return (
    <p className="rounded-md bg-bg p-3 leading-relaxed">
      {parts.map((part, index) =>
        part.bold ? (
          <strong key={index} className="rounded bg-accent-soft px-0.5 font-bold text-accent">
            {part.text}
          </strong>
        ) : (
          <span key={index}>{part.text}</span>
        ),
      )}
    </p>
  );
}
