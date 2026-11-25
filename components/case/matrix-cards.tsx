import type { ReuseAcceptance, Requirement } from "@/lib/types";
import {
  CONFIRMED_LABEL,
  REUSE_LABEL,
  canRecordReuse,
  confirmedVerdictOf,
  currentVerdictOf,
  reuseOf,
  type CaseState,
} from "@/lib/case-state";
import { VERDICT_META, VerdictBadge } from "../verdict";
import { ReasonChips } from "./evidence-parts";

const REUSE_OPTIONS: ReuseAcceptance[] = ["accepted", "rejected", "negotiating"];

// 좁은 화면(폰)에서는 대조 결과 표 대신 요구사항마다 카드 한 장으로 보인다. 표의 칸(번호·요구·판정·이유·재사용 인정·확정)을 그대로 담는다.
export function MatrixCards({
  state,
  rows,
  isCarryOver,
  selectedId,
  onSelect,
  onConfirm,
  onReuse,
}: {
  state: CaseState;
  rows: Requirement[];
  isCarryOver: boolean;
  selectedId?: string;
  onSelect: (id: string) => void;
  onConfirm: (id: string) => void;
  onReuse: (id: string, value: ReuseAcceptance) => void;
}) {
  if (rows.length === 0) {
    return <p className="card p-6 text-center text-muted">이 판정에 해당하는 요구사항이 없어요.</p>;
  }
  return (
    <ul className="space-y-2">
      {rows.map((req) => {
        const confirmed = confirmedVerdictOf(state, req.id);
        const current = currentVerdictOf(state, req);
        const reuse = reuseOf(state, req.id);
        return (
          <li
            key={req.id}
            onClick={() => onSelect(req.id)}
            className={`rounded-lg border bg-surface p-3 ${selectedId === req.id ? "border-accent" : "border-line"}`}
          >
            <p className="text-[13px]">
              <span className="num mr-2 font-semibold">{req.id}</span>
              {req.text}
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <VerdictBadge verdict={current} />
              <ReasonChips reasons={req.reasons} />
              {req.verdict === "missing" && req.reasons.length === 0 && (
                <span className="whitespace-nowrap rounded border border-[var(--missing-bar)] px-1.5 py-0.5 text-[11px] font-medium text-[var(--missing-fg)]">
                  시험 기록 없음
                </span>
              )}
              {confirmed && confirmed !== req.verdict && (
                <span className="text-[11px] text-muted">AI 판정: {VERDICT_META[req.verdict].label}</span>
              )}
            </div>
            <div className="mt-3 flex items-center justify-between gap-2" onClick={(event) => event.stopPropagation()}>
              {isCarryOver ? (
                <select
                  value={reuse ?? "not_entered"}
                  disabled={!canRecordReuse(confirmed)}
                  aria-label={`${req.id} 재사용 인정`}
                  onChange={(event) => onReuse(req.id, event.target.value as ReuseAcceptance)}
                  className="h-10 min-w-0 flex-1 rounded-md border border-line bg-surface px-2 text-[13px] disabled:opacity-50"
                >
                  <option value="not_entered" disabled>
                    재사용 인정: {REUSE_LABEL.not_entered}
                  </option>
                  {REUSE_OPTIONS.map((option) => (
                    <option key={option} value={option}>
                      {REUSE_LABEL[option]}
                    </option>
                  ))}
                </select>
              ) : (
                <span className="text-xs text-muted">{confirmed ? `확정 ${CONFIRMED_LABEL[confirmed]}` : ""}</span>
              )}
              <button
                type="button"
                onClick={() => onConfirm(req.id)}
                className="h-10 shrink-0 whitespace-nowrap rounded-md border border-line px-4 text-[13px] hover:bg-bg"
              >
                {confirmed ? "고치기" : "판정 확정"}
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
