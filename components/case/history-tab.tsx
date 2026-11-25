import type { Confirmation, Requirement } from "@/lib/types";
import { CONFIRMED_LABEL, REUSE_LABEL, confirmedVerdictOf, type CaseState } from "@/lib/case-state";
import { EmptyState } from "../empty-state";
import { VERDICT_META, VerdictBadge } from "../verdict";

// 기록 종류마다 점 색을 달리한다. 색만으로 구분하지 않도록 종류 이름을 글자로 함께 적는다.
const KIND_META: Record<Confirmation["kind"], { label: string; dot: string }> = {
  verdict_confirmed: { label: "판정 확정", dot: "var(--ok-bar)" },
  reuse_recorded: { label: "재사용 인정", dot: "var(--accent)" },
  reopened: { label: "다시 검토 열기", dot: "var(--partial-bar)" },
};

function Timeline({ state }: { state: CaseState }) {
  const entries = [...state.confirmations].reverse();
  const byId = new Map(state.requirements.map((req) => [req.id, req]));

  return (
    <ol className="relative space-y-4 border-l border-line pl-6">
      {entries.map((entry) => {
        const meta = KIND_META[entry.kind];
        const req = byId.get(entry.requirementId);
        const changed = entry.kind === "verdict_confirmed" && entry.verdict && req && req.verdict !== entry.verdict;
        return (
          <li key={entry.id} className="relative card p-3">
            <span
              aria-hidden="true"
              className="absolute -left-[31px] top-4 h-3 w-3 rounded-full ring-4 ring-bg"
              style={{ background: meta.dot }}
            />
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
              <span className="num">{entry.at}</span>
              <span className="rounded border border-line px-1.5 py-0.5 text-fg">{meta.label}</span>
              {entry.mode && <span>{entry.mode === "bulk" ? "일괄" : "개별"}</span>}
              <span>연구원이 한 일</span>
            </div>
            <p className="mt-1.5 text-[13px]">
              <span className="num mr-2 font-semibold">{entry.requirementId}</span>
              {req?.text}
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-2 text-[13px]">
              {entry.kind === "verdict_confirmed" && entry.verdict && req && (
                <>
                  <span className="text-xs text-muted">AI·규칙 판정</span>
                  <VerdictBadge verdict={req.verdict} />
                  <span aria-hidden="true" className="text-muted">
                    →
                  </span>
                  <span className="text-xs text-muted">확정</span>
                  <span className="font-medium" style={{ color: VERDICT_META[entry.verdict].fg }}>
                    {CONFIRMED_LABEL[entry.verdict]}
                  </span>
                  {changed && <span className="rounded bg-[var(--partial-bg)] px-1.5 text-xs text-[var(--partial-fg)]">AI 판정을 고쳤어요</span>}
                </>
              )}
              {entry.kind === "reuse_recorded" && entry.reuse && <span>재사용 인정: {REUSE_LABEL[entry.reuse]}</span>}
              {entry.kind === "reopened" && <span>확정을 다시 열었어요. 이전 확정과 AI 원본은 남아 있어요.</span>}
            </div>
            {entry.note && <p className="mt-1.5 text-xs text-muted">메모: {entry.note}</p>}
          </li>
        );
      })}
    </ol>
  );
}

// REV-02e 5 확정 이력: 추가만 하는 기록. 확정한 판정은 여기서 다시 열 수 있다(레퍼런스 조사 5장: 시간순 타임라인).
export function HistoryTab({
  state,
  onReopen,
}: {
  state: CaseState;
  onReopen: (requirement: Requirement) => void;
}) {
  const confirmedRows = state.requirements.filter((req) => !req.excluded && confirmedVerdictOf(state, req.id));

  return (
    <div className="space-y-4">
      <section className="card p-4">
        <h2 className="mb-2 text-[15px] font-semibold">확정한 요구사항</h2>
        {confirmedRows.length === 0 ? (
          <p className="text-muted">아직 확정한 요구사항이 없어요.</p>
        ) : (
          <ul className="divide-y divide-line">
            {confirmedRows.map((req) => (
              <li key={req.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <span>
                  <span className="mr-2 font-semibold">{req.id}</span>
                  {req.text}
                  <span className="ml-2 text-xs text-muted">
                    확정 {CONFIRMED_LABEL[confirmedVerdictOf(state, req.id)!]}
                  </span>
                </span>
                <button
                  type="button"
                  onClick={() => onReopen(req)}
                  className="h-9 rounded-md border border-line px-3 hover:bg-bg"
                >
                  다시 검토 열기
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-label="확정 기록">
        <h2 className="mb-3 text-[15px] font-semibold">기록 (최근 순)</h2>
        {state.confirmations.length === 0 ? (
          <EmptyState
            title="아직 기록이 없어요"
            description="대조 결과에서 판정을 확정하면 누가 언제 무엇을 했는지 여기에 시간순으로 쌓여요."
          />
        ) : (
          <Timeline state={state} />
        )}
      </section>
      <p className="text-xs text-muted">기록은 추가만 해요. 지우거나 고치지 않아요.</p>
    </div>
  );
}
