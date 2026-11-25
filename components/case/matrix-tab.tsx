"use client";

import { useState } from "react";
import type { CaseKind, ReuseAcceptance, Verdict } from "@/lib/types";
import {
  CONFIRMED_LABEL,
  REUSE_LABEL,
  activeRequirements,
  canRecordReuse,
  confirmedVerdictOf,
  currentVerdictOf,
  isBulkEligible,
  reuseOf,
  type CaseState,
} from "@/lib/case-state";
import { VERDICT_ORDER } from "@/lib/mock-data";
import { VERDICT_META, VerdictBadge } from "../verdict";
import { ReasonChips } from "./evidence-parts";

type Filter = "all" | Verdict;

interface MatrixTabProps {
  state: CaseState;
  kind: CaseKind;
  selectedId?: string;
  onSelect: (id: string) => void;
  onConfirm: (id: string) => void;
  onBulk: () => void;
  onReuse: (id: string, value: ReuseAcceptance) => void;
  onNotice: (message: string) => void;
}

const REUSE_OPTIONS: ReuseAcceptance[] = ["accepted", "rejected", "negotiating"];

// REV-02c 3 대조 결과(= Compliance Matrix). 판정 칸과 재사용 인정 칸은 따로 둔다.
export function MatrixTab({ state, kind, selectedId, onSelect, onConfirm, onBulk, onReuse, onNotice }: MatrixTabProps) {
  const [filter, setFilter] = useState<Filter>("all");
  const [exportPrompt, setExportPrompt] = useState<number | null>(null);
  const isCarryOver = kind === "carry_over";

  const rows = activeRequirements(state);
  const visible = rows.filter((req) => filter === "all" || currentVerdictOf(state, req) === filter);
  const eligible = rows.filter((req) => isBulkEligible(state, req));

  // 내보내기 전에 재사용 인정이 미입력인 충족·부분 검증을 알려 준다(막지는 않는다).
  function startExport() {
    const missingReuse = rows.filter((req) => {
      const verdict = currentVerdictOf(state, req);
      return isCarryOver && (verdict === "satisfied" || verdict === "partial") && !reuseOf(state, req.id);
    }).length;
    if (missingReuse > 0) setExportPrompt(missingReuse);
    else onNotice("Excel로 내보냈어요(예시 화면이라 파일은 만들지 않아요).");
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setFilter("all")}
          aria-pressed={filter === "all"}
          className={`h-9 rounded-full border px-3 text-[13px] ${
            filter === "all" ? "border-accent bg-accent-soft font-medium text-accent" : "border-line text-muted"
          }`}
        >
          전체 {rows.length}
        </button>
        {VERDICT_ORDER.map((verdict) => {
          const count = rows.filter((req) => currentVerdictOf(state, req) === verdict).length;
          return (
            <button
              key={verdict}
              type="button"
              onClick={() => setFilter(verdict)}
              aria-pressed={filter === verdict}
              className={`h-9 rounded-full border px-3 text-[13px] ${
                filter === verdict ? "border-accent bg-accent-soft font-medium text-accent" : "border-line text-muted"
              }`}
            >
              {VERDICT_META[verdict].label} {count}
            </button>
          );
        })}
        <div className="ml-auto flex flex-wrap gap-2">
          <button type="button" onClick={onBulk} className="h-9 rounded-md border border-line px-3 text-[13px] hover:bg-bg">
            충족 일괄 확정 ({eligible.length})
          </button>
          <button
            type="button"
            onClick={() => onNotice("다시 분석은 새 문서가 있을 때 새 실행을 만들어요. 다시 분석하면 재사용 인정 값은 미입력으로 돌아가요(이전 값은 확정 이력에 남아요). 예시 화면에서는 동작하지 않아요.")}
            className="h-9 rounded-md border border-line px-3 text-[13px] hover:bg-bg"
          >
            다시 분석
          </button>
          <button type="button" onClick={startExport} className="h-9 rounded-md bg-accent px-3 text-[13px] font-medium text-on-accent hover:opacity-90">
            Excel 내보내기
          </button>
        </div>
      </div>

      {exportPrompt !== null && (
        <div role="alert" className="flex flex-wrap items-center gap-3 rounded-lg border border-line bg-[var(--partial-bg)] p-3 text-[var(--partial-fg)]">
          <span className="flex-1">
            재사용 인정이 미입력인 항목이 {exportPrompt}건 있어요. 이대로 내보낼까요? (표에는 &quot;미입력&quot;으로 적혀요)
          </span>
          <button
            type="button"
            onClick={() => {
              setExportPrompt(null);
              onNotice("Excel로 내보냈어요(예시 화면이라 파일은 만들지 않아요).");
            }}
            className="h-9 rounded-md border border-current px-3"
          >
            그대로 내보내기
          </button>
          <button type="button" onClick={() => setExportPrompt(null)} className="h-9 rounded-md px-3">
            먼저 입력하기
          </button>
        </div>
      )}

      <div className="overflow-x-auto rounded-lg border border-line bg-surface">
        <table className="w-full min-w-[680px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 w-16 whitespace-nowrap px-3 font-medium">번호</th>
              <th className="h-10 px-3 font-medium">요구사항</th>
              <th className="h-10 px-3 font-medium">판정</th>
              <th className="h-10 px-3 font-medium">이유</th>
              {isCarryOver && <th className="h-10 px-3 font-medium">재사용 인정</th>}
              <th className="h-10 px-3 text-right font-medium">확정</th>
            </tr>
          </thead>
          <tbody>
            {visible.length === 0 && (
              <tr>
                <td colSpan={isCarryOver ? 6 : 5} className="h-24 text-center text-muted">
                  이 판정에 해당하는 요구사항이 없어요.
                </td>
              </tr>
            )}
            {visible.map((req) => {
              const confirmed = confirmedVerdictOf(state, req.id);
              const current = currentVerdictOf(state, req);
              const reuse = reuseOf(state, req.id);
              return (
                <tr
                  key={req.id}
                  onClick={() => onSelect(req.id)}
                  aria-selected={selectedId === req.id}
                  className={`cursor-pointer border-b border-line last:border-b-0 ${
                    selectedId === req.id ? "bg-accent-soft" : "hover:bg-bg"
                  }`}
                >
                  <td className="num whitespace-nowrap px-3 py-2 font-medium">{req.id}</td>
                  <td className="px-3 py-2">{req.text}</td>
                  <td className="px-3 py-2">
                    <VerdictBadge verdict={current} />
                    {confirmed && confirmed !== req.verdict && (
                      <span className="mt-1 block text-[11px] text-muted">AI 판정: {VERDICT_META[req.verdict].label}</span>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    <ReasonChips reasons={req.reasons} />
                  </td>
                  {isCarryOver && (
                    <td className="px-3 py-2" onClick={(event) => event.stopPropagation()}>
                      <select
                        value={reuse ?? "not_entered"}
                        disabled={!canRecordReuse(confirmed)}
                        title={canRecordReuse(confirmed) ? undefined : "판정을 확정한 뒤에 적을 수 있어요(충족·부분 검증)"}
                        aria-label={`${req.id} 재사용 인정`}
                        onChange={(event) => onReuse(req.id, event.target.value as ReuseAcceptance)}
                        className="h-9 rounded-md border border-line bg-surface px-2 disabled:opacity-50"
                      >
                        <option value="not_entered" disabled>
                          {REUSE_LABEL.not_entered}
                        </option>
                        {REUSE_OPTIONS.map((option) => (
                          <option key={option} value={option}>
                            {REUSE_LABEL[option]}
                          </option>
                        ))}
                      </select>
                    </td>
                  )}
                  <td className="px-3 py-2 text-right" onClick={(event) => event.stopPropagation()}>
                    {confirmed ? (
                      <span className="mr-2 text-xs text-muted">확정 {CONFIRMED_LABEL[confirmed]}</span>
                    ) : null}
                    <button
                      type="button"
                      onClick={() => onConfirm(req.id)}
                      className="h-9 rounded-md border border-line px-3 hover:bg-bg"
                    >
                      {confirmed ? "고치기" : "판정 확정"}
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
