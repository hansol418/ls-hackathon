"use client";

import { useState } from "react";
import type { HistoryEntry } from "@/lib/mock-admin";
import { listHistory } from "@/lib/store/supabase-menus";
import { useLoaded } from "./use-loaded";
import { DialogButtons, DialogFrame } from "./dialog-frame";
import { PageHeader } from "./card";

const KIND_LABEL: Record<HistoryEntry["kind"], string> = {
  verdict_confirmed: "판정 확정",
  reuse_recorded: "재사용 인정",
  reopened: "다시 검토 열기",
};

type Filter = "all" | HistoryEntry["kind"];

// HIST-01 확정 이력: 내 검토 건의 확정 기록을 DB에서 모아 본다. 추가만 하는 기록이라 고치거나 지우지 않는다.
export function HistoryView() {
  const [filter, setFilter] = useState<Filter>("all");
  const [selected, setSelected] = useState<HistoryEntry | undefined>();

  const { value: history, error } = useLoaded(listHistory);
  const rows = (history ?? []).filter((entry) => filter === "all" || entry.kind === filter);
  const filters: Array<[Filter, string]> = [
    ["all", "전체"],
    ["verdict_confirmed", "판정 확정"],
    ["reuse_recorded", "재사용 인정"],
    ["reopened", "다시 검토 열기"],
  ];

  return (
    <>
      <PageHeader title="확정 이력" description="내가 확정하거나 고친 기록이에요. 기록은 추가만 해요." />

      <div className="mb-3 flex flex-wrap gap-2">
        {filters.map(([value, label]) => (
          <button
            key={value}
            type="button"
            onClick={() => setFilter(value)}
            aria-pressed={filter === value}
            className={`h-9 rounded-full border px-3 text-[13px] ${
              filter === value ? "border-accent bg-accent-soft font-medium text-accent" : "border-line text-muted hover:text-fg"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {error && <p role="alert" className="mb-3 rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">{error}</p>}
      <div className="overflow-x-auto card">
        <table className="w-full min-w-[720px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 px-4 font-medium">시각</th>
              <th className="h-10 px-4 font-medium">검토 건</th>
              <th className="h-10 px-4 font-medium">요구사항</th>
              <th className="h-10 px-4 font-medium">기록</th>
              <th className="h-10 px-4 font-medium">확정자</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={5} className="h-24 text-center text-muted">
                  {history === null && !error ? "확정 이력을 불러오는 중…" : "이 종류의 기록이 아직 없어요. 검토 건의 대조 결과에서 판정을 확정하면 여기에 쌓여요."}
                </td>
              </tr>
            )}
            {rows.map((entry) => (
              <tr
                key={entry.id}
                onClick={() => setSelected(entry)}
                className="cursor-pointer border-b border-line last:border-b-0 hover:bg-accent-soft"
              >
                <td className="num h-10 px-4 text-muted">{entry.at}</td>
                <td className="px-4 py-2">{entry.caseTitle}</td>
                <td className="px-4 py-2 font-medium">{entry.requirementId}</td>
                <td className="px-4 py-2">{entry.summary}</td>
                <td className="px-4 py-2 text-muted">{entry.by}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <DialogFrame open={!!selected} onClose={() => setSelected(undefined)} title="확정 기록 상세">
        {selected && (
          <div className="space-y-3">
            <dl className="grid grid-cols-[88px_1fr] gap-y-2 text-sm">
              <dt className="text-muted">검토 건</dt>
              <dd>{selected.caseTitle}</dd>
              <dt className="text-muted">요구사항</dt>
              <dd>{selected.requirementId}</dd>
              <dt className="text-muted">종류</dt>
              <dd>{KIND_LABEL[selected.kind]}</dd>
              <dt className="text-muted">기록</dt>
              <dd>{selected.summary}</dd>
              {selected.aiVerdict && (
                <>
                  <dt className="text-muted">AI 원본</dt>
                  <dd>{selected.aiVerdict}</dd>
                </>
              )}
              <dt className="text-muted">확정자</dt>
              <dd>
                {selected.by} · <span className="num">{selected.at}</span>
              </dd>
              <dt className="text-muted">메모</dt>
              <dd>{selected.note ?? "-"}</dd>
            </dl>
            <form
              onSubmit={(event) => {
                event.preventDefault();
                setSelected(undefined);
              }}
            >
              <DialogButtons onCancel={() => setSelected(undefined)} submitLabel="확인" />
            </form>
          </div>
        )}
      </DialogFrame>
    </>
  );
}
