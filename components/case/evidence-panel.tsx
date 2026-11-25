"use client";

import type { ConditionCheck, Requirement, Verdict } from "@/lib/types";
import { formatMissingCondition } from "@/lib/missing-condition";
import { VerdictBadge } from "../verdict";
import { BulkExcludeNote, HighlightedQuote, ReasonChips } from "./evidence-parts";
import { TestEvidenceList } from "./test-evidence-list";

// 조건별 확인: "조건 3개 중 2개 충족"과 조건마다 ✓/✕. 판정은 규칙이 내고 이 목록은 근거를 풀어 보여 줄 뿐이다.
function ConditionList({ conditions }: { conditions: ConditionCheck[] }) {
  const met = conditions.filter((item) => item.met).length;
  return (
    <section>
      <h3 className="mb-1 text-xs text-muted">
        조건 확인 · <span className="num">{conditions.length}개 중 {met}개 충족</span>
      </h3>
      <ul className="divide-y divide-line rounded-md border border-line">
        {conditions.map((item) => (
          <li key={item.label} className="flex items-start gap-2 px-3 py-2 text-[13px]">
            <span
              aria-hidden="true"
              className={`mt-0.5 w-4 shrink-0 text-center font-semibold ${
                item.met ? "text-[var(--ok-fg)]" : "text-[var(--missing-fg)]"
              }`}
            >
              {item.met ? "✓" : "✕"}
            </span>
            <span className="flex-1">
              {item.label}
              <span className="sr-only">{item.met ? " 충족" : " 미충족"}</span>
            </span>
            {item.note && <span className="shrink-0 text-xs text-muted">{item.note}</span>}
          </li>
        ))}
      </ul>
    </section>
  );
}

// REV-02c-S1 근거 패널. 순서는 판정 → 이유 → 조건 확인 → 근거 원문 → 처리 버튼이다(레퍼런스 조사 4-2).
export function EvidencePanel({
  requirement,
  currentVerdict,
  confirmed,
  onConfirm,
  onClose,
}: {
  requirement?: Requirement;
  currentVerdict?: Verdict;
  confirmed?: boolean;
  onConfirm?: (id: string) => void;
  onClose: () => void;
}) {
  return (
    <aside
      aria-label="근거"
      className="fixed inset-x-0 bottom-[calc(3.5rem+env(safe-area-inset-bottom))] z-20 flex max-h-[70vh] md:bottom-0 md:max-h-[75vh] flex-col overflow-hidden rounded-t-xl border border-line bg-surface shadow-lg lg:static lg:max-h-none lg:w-[26rem] lg:shrink-0 lg:rounded-lg lg:shadow-none"
    >
      <div className="flex items-center justify-between border-b border-line px-4">
        <h2 className="h-11 content-center text-[13px] font-medium text-accent">근거</h2>
        <button onClick={onClose} aria-label="패널 닫기" className="h-9 rounded-md px-2 text-muted hover:bg-bg">
          닫기
        </button>
      </div>

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
        {!requirement && (
          <p className="rounded-md border border-dashed border-line p-6 text-center text-muted">
            대조 결과 표에서 요구사항을 고르면 요구 원문과 시험 원문을 나란히 보여 줘요.
          </p>
        )}

        {requirement && (
          <>
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="num text-[15px] font-semibold">{requirement.id}</span>
                {currentVerdict && <VerdictBadge verdict={currentVerdict} />}
                <ReasonChips reasons={requirement.reasons} />
              </div>
              <p className="text-sm">{requirement.text}</p>
              {requirement.explanation && <p className="text-[13px] text-muted">{requirement.explanation}</p>}
              {requirement.reasons.includes("edition_incomparable") && (
                <p className="rounded-md bg-bg p-3 text-[13px] text-muted">
                  요구가 정한 규격판과 시험의 판이 달라요. 시험 값이 같아도 충족으로 보지 않고, 연구원이 판 사이의
                  변경점을 보고 정해요(옛 판의 &quot;합&quot;을 새 판 요구의 충족으로 옮기지 않아요).
                </p>
              )}
            </div>

            {requirement.conditions && requirement.conditions.length > 0 && (
              <ConditionList conditions={requirement.conditions} />
            )}

            {requirement.missing.length > 0 && (
              <section>
                <h3 className="mb-1 text-xs text-muted">빠진 조건</h3>
                <ul className="list-disc space-y-1 pl-5 text-[13px]">
                  {requirement.missing.map((item) => (
                    <li key={formatMissingCondition(item)}>{formatMissingCondition(item)}</li>
                  ))}
                </ul>
              </section>
            )}

            {requirement.risk && (
              <p className="rounded-md bg-[var(--partial-bg)] p-3 text-[13px] text-[var(--partial-fg)]">
                <span className="font-medium">위험: </span>
                {requirement.risk}
              </p>
            )}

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
                시험 원문 · {requirement.testEvidence?.length ? "짝 시험 행" : "시험 기록 없음"}
              </h3>
              <TestEvidenceList rows={requirement.testEvidence} note={requirement.note} />
            </section>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
              <span className="num">짝 확신도 {requirement.matchConfidence.toFixed(2)}</span>
              <BulkExcludeNote reasons={requirement.bulkExclude} />
            </div>
          </>
        )}
      </div>

      {requirement && onConfirm && (
        <div className="flex items-center justify-between gap-3 border-t border-line bg-surface px-4 py-3">
          <span className="text-xs text-muted">
            {confirmed ? "이미 확정했어요. 다시 보려면 확정 이력에서 열어요." : "근거를 확인한 뒤 판정을 확정해요."}
          </span>
          <button
            type="button"
            disabled={confirmed}
            onClick={() => onConfirm(requirement.id)}
            className="h-10 shrink-0 rounded-md bg-accent px-4 text-[13px] font-medium text-on-accent hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            판정 확정
          </button>
        </div>
      )}
    </aside>
  );
}
