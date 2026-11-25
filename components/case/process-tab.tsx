import { CheckIcon } from "../icons";

const STEPS = [
  "문서 읽기",
  "요구·시험 항목 자르기",
  "짝짓기(요구 ↔ 시험 항목)",
  "규칙 판정",
  "확인 필요 가리기",
];

// REV-02f 처리 과정: 도구 내부 처리 단계와 연구원 확정 진행을 한 줄로 보여 준다.
export function ProcessTab({ confirmed, total }: { confirmed: number; total: number }) {
  return (
    <ol className="space-y-2">
      {STEPS.map((step) => (
        <li key={step} className="flex items-center gap-3 rounded-lg border border-line bg-surface p-3">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[var(--ok-bg)] text-[var(--ok-fg)]">
            <CheckIcon width={14} height={14} />
          </span>
          <span className="flex-1">{step}</span>
          <span className="text-xs text-muted">완료 (예시)</span>
        </li>
      ))}
      <li className="flex items-center gap-3 rounded-lg border border-line bg-surface p-3">
        <span className="num flex h-6 w-6 items-center justify-center rounded-full bg-accent-soft text-xs text-accent">
          6
        </span>
        <span className="flex-1">연구원 확정</span>
        <span className="num text-xs text-muted">
          {confirmed} / {total}건 확정
        </span>
      </li>
    </ol>
  );
}
