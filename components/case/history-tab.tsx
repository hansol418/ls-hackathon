import type { Confirmation, Requirement } from "@/lib/types";
import { CONFIRMED_LABEL, REUSE_LABEL, confirmedVerdictOf, type CaseState } from "@/lib/case-state";

function describe(entry: Confirmation): string {
  if (entry.kind === "verdict_confirmed" && entry.verdict) {
    return `판정 확정: ${CONFIRMED_LABEL[entry.verdict]}`;
  }
  if (entry.kind === "reuse_recorded" && entry.reuse) return `재사용 인정: ${REUSE_LABEL[entry.reuse]}`;
  return "다시 검토 열기";
}

// REV-02e 5 확정 이력: 추가만 하는 기록. 확정한 판정은 여기서 다시 열 수 있다.
export function HistoryTab({
  state,
  onReopen,
}: {
  state: CaseState;
  onReopen: (requirement: Requirement) => void;
}) {
  const confirmedRows = state.requirements.filter((req) => !req.excluded && confirmedVerdictOf(state, req.id));
  const entries = [...state.confirmations].reverse();

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-line bg-surface p-4">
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

      <div className="overflow-x-auto rounded-lg border border-line bg-surface">
        <table className="w-full min-w-[640px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 px-4 font-medium">시각</th>
              <th className="h-10 px-4 font-medium">요구사항</th>
              <th className="h-10 px-4 font-medium">기록</th>
              <th className="h-10 px-4 font-medium">방식</th>
              <th className="h-10 px-4 font-medium">메모</th>
            </tr>
          </thead>
          <tbody>
            {entries.length === 0 && (
              <tr>
                <td colSpan={5} className="h-24 text-center text-muted">
                  아직 기록이 없어요. 판정을 확정하면 여기에 쌓여요.
                </td>
              </tr>
            )}
            {entries.map((entry) => (
              <tr key={entry.id} className="border-b border-line last:border-b-0">
                <td className="num h-10 px-4 text-muted">{entry.at}</td>
                <td className="px-4 py-2 font-medium">{entry.requirementId}</td>
                <td className="px-4 py-2">{describe(entry)}</td>
                <td className="px-4 py-2 text-muted">
                  {entry.mode === "bulk" ? "일괄" : entry.mode === "single" ? "개별" : "-"}
                </td>
                <td className="px-4 py-2 text-muted">{entry.note || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-muted">기록은 추가만 해요. 지우거나 고치지 않아요.</p>
    </div>
  );
}
