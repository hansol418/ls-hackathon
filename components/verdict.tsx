import type { ReactNode } from "react";
import type { CaseKind, Verdict, VerdictCounts } from "@/lib/types";
import { VERDICT_ORDER, totalOf } from "@/lib/mock-data";
import { CheckIcon, CrossIcon, HalfIcon, QuestionIcon } from "./icons";

interface VerdictMeta {
  label: string;
  icon: ReactNode;
  fg: string;
  bg: string;
  bar: string;
}

// 판정 이름은 GLOSSARY.md 기준(충족 / 부분 검증 / 누락 / 확인 필요).
export const VERDICT_META: Record<Verdict, VerdictMeta> = {
  satisfied: {
    label: "충족",
    icon: <CheckIcon width={14} height={14} />,
    fg: "var(--ok-fg)",
    bg: "var(--ok-bg)",
    bar: "var(--ok-bar)",
  },
  partial: {
    label: "부분 검증",
    icon: <HalfIcon width={14} height={14} />,
    fg: "var(--partial-fg)",
    bg: "var(--partial-bg)",
    bar: "var(--partial-bar)",
  },
  missing: {
    label: "누락",
    icon: <CrossIcon width={14} height={14} />,
    fg: "var(--missing-fg)",
    bg: "var(--missing-bg)",
    bar: "var(--missing-bar)",
  },
  needs_review: {
    label: "확인 필요",
    icon: <QuestionIcon width={14} height={14} />,
    fg: "var(--review-fg)",
    bg: "var(--review-bg)",
    bar: "var(--review-bar)",
  },
};

export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const meta = VERDICT_META[verdict];
  return (
    <span
      className="inline-flex items-center gap-1 whitespace-nowrap rounded-md px-2 py-0.5 text-xs font-medium"
      style={{ color: meta.fg, background: meta.bg }}
    >
      {meta.icon}
      {meta.label}
    </span>
  );
}

export function KindBadge({ kind }: { kind: CaseKind }) {
  const isCarryOver = kind === "carry_over";
  return (
    <span className="inline-flex whitespace-nowrap rounded-md border border-line px-2 py-0.5 text-xs text-muted">
      {isCarryOver ? "(나) 기존 결과 재사용" : "(가) 같은 프로젝트"}
    </span>
  );
}

// 검토 건 하나의 판정 분포를 가로 막대 하나로 보여 준다. 분석 전이면 빈 틀만 보인다.
export function VerdictBar({ counts }: { counts: VerdictCounts }) {
  const total = totalOf(counts);
  const description = VERDICT_ORDER.map(
    (key) => `${VERDICT_META[key].label} ${counts[key]}건`,
  ).join(", ");
  return (
    <div
      role="img"
      aria-label={total === 0 ? "분석 전" : description}
      title={total === 0 ? "분석 전" : description}
      className="flex h-2 w-full min-w-24 overflow-hidden rounded-full bg-line"
    >
      {total > 0 &&
        VERDICT_ORDER.map((key) => (
          <div
            key={key}
            style={{ width: `${(counts[key] / total) * 100}%`, background: VERDICT_META[key].bar }}
          />
        ))}
    </div>
  );
}
