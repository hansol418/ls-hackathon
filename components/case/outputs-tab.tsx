"use client";

import { useState } from "react";
import { formatMissingCondition } from "@/lib/missing-condition";
import { REASON_LABEL, activeRequirements, currentVerdictOf, type CaseState } from "@/lib/case-state";
import { VerdictBadge } from "../verdict";

// REV-02d 4 결과물: DR 요약(한 장)과 보완 시험 계획 초안. 확정 값을 기준으로 만든다.
// onDownload가 있으면(실제 검토 건) 서버가 만든 Excel(Compliance Matrix·DR 요약·보완 시험 계획)을 받는다.
export function OutputsTab({ state, onDownload }: { state: CaseState; onDownload?: () => Promise<void> }) {
  const gaps = activeRequirements(state).filter((req) => {
    const verdict = currentVerdictOf(state, req);
    return verdict === "partial" || verdict === "missing";
  });

  return (
    <div className="space-y-4">
      <section className="card p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[15px] font-semibold">DR 요약 (한 장)</h2>
          <span className="num text-sm text-muted">검증 갭 {gaps.length}건</span>
        </div>
        {gaps.length === 0 ? (
          <p className="rounded-md bg-bg p-4 text-center text-muted">부분 검증이나 누락이 아직 없어요.</p>
        ) : (
          <ul className="divide-y divide-line">
            {gaps.map((req) => (
              <li key={req.id} className="space-y-1 py-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">{req.id}</span>
                  <VerdictBadge verdict={currentVerdictOf(state, req)} />
                  <span>{req.text}</span>
                </div>
                {req.reasons.length > 0 && (
                  <p className="text-xs text-muted">이유: {req.reasons.map((reason) => REASON_LABEL[reason]).join(", ")}</p>
                )}
                {req.missing.map((item) => (
                  <p key={formatMissingCondition(item)} className="text-[13px]">
                    빠진 조건: {formatMissingCondition(item)}
                  </p>
                ))}
                <p className="text-[13px] text-muted">
                  위험: {req.risk ?? "이 조건을 시험하지 않은 채 제출하면 재시험과 승인 지연으로 이어질 수 있어요(예시 문구)."}
                </p>
              </li>
            ))}
          </ul>
        )}
        {onDownload ? (
          <DownloadButton onDownload={onDownload} />
        ) : (
          <p className="mt-3 text-xs text-muted">화면과 Excel 시트로 내보내요. 이 화면은 예시라 파일은 만들지 않아요.</p>
        )}
      </section>

      <section className="card p-4">
        <h2 className="mb-2 text-[15px] font-semibold">보완 시험 계획 초안</h2>
        {gaps.length === 0 ? (
          <p className="text-muted">보완할 시험이 없어요.</p>
        ) : (
          <ul className="list-disc space-y-1 pl-5">
            {gaps.map((req) => (
              <li key={req.id}>
                {req.id}: {req.missing.length > 0 ? req.missing.map(formatMissingCondition).join(" / ") : "시험 항목 추가"}를
                채우는 시험 후보
              </li>
            ))}
          </ul>
        )}
        <p className="mt-3 text-xs text-muted">연구원이 승인하기 전에는 초안이에요(우선순위 P3, 이번 뼈대에서는 목록만).</p>
      </section>
    </div>
  );
}

function DownloadButton({ onDownload }: { onDownload: () => Promise<void> }) {
  const [state, setState] = useState<{ busy: boolean; error: string }>({ busy: false, error: "" });
  async function run() {
    setState({ busy: true, error: "" });
    try {
      await onDownload();
      setState({ busy: false, error: "" });
    } catch (reason) {
      setState({ busy: false, error: reason instanceof Error ? reason.message : String(reason) });
    }
  }
  return (
    <div className="mt-3 flex flex-wrap items-center gap-3">
      <button type="button" onClick={run} disabled={state.busy}
        className="h-10 rounded-md bg-accent px-4 text-[13px] font-medium text-on-accent hover:opacity-90 disabled:opacity-60">
        {state.busy ? "Excel 만드는 중…" : "Excel로 받기 (Compliance Matrix · DR 요약 · 보완 시험 계획)"}
      </button>
      <span className="text-xs text-muted">확정한 값이 바로 반영돼요.</span>
      {state.error && <p role="alert" className="w-full text-[13px] text-[var(--missing-fg)]">{state.error}</p>}
    </div>
  );
}
