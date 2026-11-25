// 분석 실행 기록(analysis_runs.step_log) → 처리 과정 화면의 단계. 엔진은 단계가 끝나거나 실패할 때만 기록을 붙인다
// (engine/usecases/save_analysis.py StepLog). 그래서 "진행 중"은 마지막 기록 다음 단계로 정한다.
// 처리 과정 화면(components/case/process-tab.tsx)의 Step과 같은 모양이다. lib가 화면을 알지 않도록 여기서 따로 적는다.
export type Step = { name: string; doing: string; state: "done" | "running" | "waiting" | "failed"; detail: string };

type LogEntry = { step: string; status: string; count?: unknown; seconds?: number; error?: string };
type Run = { status: "running" | "succeeded" | "failed"; stepLog: LogEntry[] } | null;

const ORDER = [
  { key: "extract", name: "문서 읽기", doing: "요구·시험 문서 읽는 중", unit: "" },
  { key: "match", name: "짝 맞추기", doing: "짝 맞추는 중", unit: "짝" },
  { key: "judge", name: "판정", doing: "판정 중", unit: "판정" },
  { key: "explain", name: "설명 붙이기", doing: "설명 쓰는 중", unit: "설명" },
] as const;

const COUNT_LABEL: Record<string, string> = { requirements: "요구", test_items: "시험 항목" };

function countText(count: unknown, unit: string): string {
  if (typeof count === "number") return `${unit} ${count}개`;
  if (count && typeof count === "object") {
    return Object.entries(count as Record<string, unknown>).map(([key, value]) => `${COUNT_LABEL[key] ?? key} ${value}개`).join(" · ");
  }
  return "";
}

export function stepsFromRun(run: Run): Step[] {
  const log = run?.stepLog ?? [];
  const entryOf = (key: string) => log.find((entry) => entry.step === key);
  const firstOpen = ORDER.findIndex((item) => entryOf(item.key)?.status !== "done");
  return ORDER.map((item, index) => {
    const entry = entryOf(item.key);
    const base = { name: item.name, doing: item.doing };
    if (entry?.status === "done") {
      return { ...base, state: "done", detail: [countText(entry.count, item.unit), `${entry.seconds ?? 0}초`].filter(Boolean).join(" · ") };
    }
    if (entry?.status === "failed" || (run?.status === "failed" && index === firstOpen && !log.some((e) => e.status === "failed"))) {
      return { ...base, state: "failed", detail: `${entry?.error ?? "분석이 멈췄어요"}. 다시 분석하려면 검토 건을 새로 만들어 문서를 올려 주세요.` };
    }
    if (run?.status === "running" && index === firstOpen) return { ...base, state: "running", detail: "진행 중이에요" };
    return { ...base, state: "waiting", detail: "기다리는 중" };
  });
}
