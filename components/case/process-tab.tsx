import { CheckIcon } from "../icons";
import { exampleRun } from "@/lib/mock-run";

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
      <li className="rounded-lg border border-line bg-surface p-3 text-[13px]">
        <p className="mb-2 font-medium">분석 실행 정보 (예시)</p>
        <dl className="grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1 text-muted">
          <dt>실행 시각</dt>
          <dd className="num">{exampleRun.startedAt}</dd>
          <dt>규칙 버전</dt>
          <dd className="num">{exampleRun.ruleVersion}</dd>
          <dt>AI</dt>
          <dd>
            {exampleRun.provider} · {exampleRun.model}
          </dd>
          <dt>지시문 버전</dt>
          <dd className="num">{exampleRun.promptVersion}</dd>
          <dt>AI 호출 시간</dt>
          <dd className="num">{exampleRun.calls.map((call) => `${call.step} ${call.seconds}초`).join(" · ")}</dd>
        </dl>
        <p className="mt-2 text-xs text-muted">같은 규칙·지시문 버전이면 같은 입력에서 같은 판정이 나와요. 다시 분석하면 새 실행이 생겨요.</p>
      </li>
    </ol>
  );
}
