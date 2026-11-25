"use client";

import { useState } from "react";
import type { Requirement, Verdict } from "@/lib/types";
import { formatMissingCondition } from "@/lib/missing-condition";
import { VerdictBadge } from "../verdict";
import { ChatPanel } from "../chat-panel";
import { BulkExcludeNote, HighlightedQuote, ReasonChips } from "./evidence-parts";

type PanelTab = "evidence" | "chat";

// REV-02c-S1 근거 패널 + CHAT-01 챗봇 자리. 요구 원문은 위, 시험 원문은 아래에 둔다.
export function EvidencePanel({
  requirement,
  currentVerdict,
  onClose,
}: {
  requirement?: Requirement;
  currentVerdict?: Verdict;
  onClose: () => void;
}) {
  const [tab, setTab] = useState<PanelTab>("evidence");

  return (
    <aside
      aria-label="근거와 챗봇"
      className="fixed inset-x-0 bottom-0 z-20 max-h-[75vh] overflow-y-auto rounded-t-xl border border-line bg-surface shadow-lg lg:static lg:max-h-none lg:w-96 lg:shrink-0 lg:rounded-lg lg:shadow-none"
    >
      <div className="flex items-center justify-between border-b border-line px-4">
        <div role="tablist" className="flex">
          {(
            [
              ["evidence", "근거"],
              ["chat", "챗봇"],
            ] as const
          ).map(([value, label]) => (
            <button
              key={value}
              role="tab"
              aria-selected={tab === value}
              onClick={() => setTab(value)}
              className={`h-11 border-b-2 px-3 text-[13px] ${
                tab === value ? "border-accent font-medium text-accent" : "border-transparent text-muted"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <button onClick={onClose} aria-label="패널 닫기" className="h-9 rounded-md px-2 text-muted hover:bg-bg">
          닫기
        </button>
      </div>

      <div className="space-y-4 p-4">
        {tab === "chat" && <ChatPanel />}

        {tab === "evidence" && !requirement && (
          <p className="rounded-md border border-dashed border-line p-6 text-center text-muted">
            대조 결과 표에서 요구사항을 고르면 요구 원문과 시험 원문을 나란히 보여 줘요.
          </p>
        )}

        {tab === "evidence" && requirement && (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{requirement.id}</span>
              {currentVerdict && <VerdictBadge verdict={currentVerdict} />}
              <ReasonChips reasons={requirement.reasons} />
            </div>
            <p className="text-sm">{requirement.text}</p>

            <section>
              <h3 className="mb-1 text-xs text-muted">
                요구 원문 · {requirement.requirementEvidence.doc} {requirement.requirementEvidence.where}
              </h3>
              <HighlightedQuote
                quote={requirement.requirementEvidence.quote}
                marks={requirement.requirementEvidence.marks}
              />
            </section>

            <section>
              <h3 className="mb-1 text-xs text-muted">
                시험 원문 ·{" "}
                {requirement.testEvidence
                  ? `${requirement.testEvidence.doc} ${requirement.testEvidence.where}`
                  : "대응하는 시험 항목 없음"}
              </h3>
              {requirement.testEvidence ? (
                <HighlightedQuote quote={requirement.testEvidence.quote} marks={requirement.testEvidence.marks} />
              ) : (
                <p className="rounded-md bg-bg p-3 text-muted">{requirement.note ?? "시험 원문이 없어요."}</p>
              )}
            </section>

            {requirement.missing.length > 0 && (
              <section>
                <h3 className="mb-1 text-xs text-muted">빠진 조건</h3>
                <ul className="list-disc space-y-1 pl-5">
                  {requirement.missing.map((item) => (
                    <li key={formatMissingCondition(item)}>{formatMissingCondition(item)}</li>
                  ))}
                </ul>
              </section>
            )}

            <p className="num text-xs text-muted">짝 확신도 {requirement.matchConfidence.toFixed(2)}</p>
            <BulkExcludeNote reasons={requirement.bulkExclude} />
          </>
        )}
      </div>
    </aside>
  );
}
