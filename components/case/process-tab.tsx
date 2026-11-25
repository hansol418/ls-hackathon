import { CheckIcon } from "../icons";
import { exampleRun } from "@/lib/mock-run";

// 엔진은 5번 나눠 부른다(docs/engine-api.md): 요구 읽기와 시험 읽기를 동시에 → 짝 맞추기 → 판정 → 설명.
// 요구 목록이 먼저 오면 바로 요구사항 표를 띄우고, 판정이 오면 표를 채우고, 설명은 나중에 붙인다.
export type StepState = "done" | "running" | "waiting" | "failed";

export interface Step {
  name: string;
  doing: string;
  state: StepState;
  detail: string;
  parallel?: boolean; // 앞 단계와 동시에 보낸다
}

export const EXAMPLE_STEPS: Step[] = [
  { name: "요구 문서 읽기", doing: "요구 읽는 중", state: "done", detail: "요구 12개 · 7.4초. 목록이 오면 바로 요구사항 표에 띄워요", parallel: true },
  { name: "시험 문서 읽기", doing: "시험 읽는 중", state: "done", detail: "시험 항목 20개 · 13.1초(저장된 성적서는 0.5초)", parallel: true },
  { name: "짝 맞추기", doing: "짝 맞추는 중", state: "done", detail: "요구 12개 중 11개에 짝 · 6.5초" },
  { name: "판정", doing: "판정 중", state: "done", detail: "충족 4 · 부분 검증 5 · 누락 1 · 확인 필요 2 · AI 없이 규칙으로 1초 미만" },
  { name: "설명 붙이기", doing: "설명 쓰는 중", state: "done", detail: "설명 7개 · 판정 뒤 약 7초. 근거 패널에 나중에 붙어요" },
];

// 진행 중과 실패일 때의 모양을 보여 주는 예시. 실패하면 단계, 원인, 다시 시도 방법을 함께 알린다(Spec FR-052, 오류 코드 AI_FAILED).
const RUNNING_PREVIEW: Step[] = [
  { ...EXAMPLE_STEPS[0], state: "done" },
  { ...EXAMPLE_STEPS[1], state: "running", detail: "시험 항목을 읽고 있어요" },
  { ...EXAMPLE_STEPS[2], state: "waiting", detail: "두 문서가 모두 읽히면 시작해요" },
  { ...EXAMPLE_STEPS[3], state: "waiting", detail: "기다리는 중" },
  { ...EXAMPLE_STEPS[4], state: "waiting", detail: "기다리는 중" },
];
const FAILED_PREVIEW: Step[] = [
  { ...EXAMPLE_STEPS[0], state: "done" },
  { ...EXAMPLE_STEPS[1], state: "done" },
  { ...EXAMPLE_STEPS[2], state: "failed", detail: "AI 호출이 실패했어요(짝 맞추기). 읽은 결과는 그대로 있으니 \"다시 분석\"을 눌러 주세요." },
  { ...EXAMPLE_STEPS[3], state: "waiting", detail: "기다리는 중" },
  { ...EXAMPLE_STEPS[4], state: "waiting", detail: "기다리는 중" },
];

const STATE_LABEL: Record<StepState, string> = { done: "완료", running: "진행 중", waiting: "대기", failed: "실패" };

function StepMark({ step, index }: { step: Step; index: number }) {
  const base = "flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs";
  if (step.state === "done") {
    return (
      <span className={`${base} bg-[var(--ok-bg)] text-[var(--ok-fg)]`}>
        <CheckIcon width={14} height={14} />
      </span>
    );
  }
  if (step.state === "failed") return <span className={`${base} bg-[var(--missing-bg)] text-[var(--missing-fg)]`}>✕</span>;
  if (step.state === "running") return <span className={`${base} num bg-accent-soft text-accent`}>{index + 1}</span>;
  return <span className={`${base} num border border-line text-muted`}>{index + 1}</span>;
}

export function StepList({ steps }: { steps: Step[] }) {
  return (
    <ol className="space-y-2">
      {steps.map((step, index) => (
        <li key={step.name} className="flex items-start gap-3 card p-3">
          <StepMark step={step} index={index} />
          <div className="min-w-0 flex-1">
            <p className="flex flex-wrap items-center gap-2">
              {step.state === "running" ? step.doing : step.name}
              {step.parallel && (
                <span className="rounded border border-line px-1.5 text-[11px] text-muted">동시에 보냄</span>
              )}
            </p>
            <p className={`text-xs ${step.state === "failed" ? "text-[var(--missing-fg)]" : "text-muted"}`}>{step.detail}</p>
          </div>
          <span className="shrink-0 text-xs text-muted">{STATE_LABEL[step.state]}</span>
        </li>
      ))}
    </ol>
  );
}

// REV-02f 처리 과정: 엔진 5단계의 진행과 연구원 확정 진행을 한 화면에 보여 준다.
export function ProcessTab({ confirmed, total }: { confirmed: number; total: number }) {
  return (
    <div className="space-y-4">
      <StepList steps={EXAMPLE_STEPS} />
      <div className="flex items-center gap-3 card p-3">
        <span className="num flex h-6 w-6 items-center justify-center rounded-full bg-accent-soft text-xs text-accent">6</span>
        <span className="flex-1">연구원 확정</span>
        <span className="num text-xs text-muted">
          {confirmed} / {total}건 확정
        </span>
      </div>

      <section className="card p-3 text-[13px]">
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
        <p className="mt-2 text-xs text-muted">
          같은 규칙·지시문 버전이면 같은 입력에서 같은 판정이 나와요. 다시 분석하면 새 실행이 생겨요.
        </p>
      </section>

      <details className="card p-3 text-[13px]">
        <summary className="cursor-pointer font-medium">진행 중·실패일 때 이렇게 보여요 (예시)</summary>
        <p className="mb-2 mt-3 text-xs text-muted">분석 중 (요청마다 1분 안쪽)</p>
        <StepList steps={RUNNING_PREVIEW} />
        <p className="mb-2 mt-4 text-xs text-muted">실패했을 때</p>
        <StepList steps={FAILED_PREVIEW} />
      </details>
    </div>
  );
}
