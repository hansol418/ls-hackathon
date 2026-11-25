"use client";

import { useReducer, useState } from "react";
import { PageHeader } from "../card";
import { KindBadge } from "../verdict";
import type { Confirmation, Requirement, ReviewCase } from "@/lib/types";
import {
  activeRequirements,
  caseReducer,
  confirmedVerdictOf,
  currentVerdictOf,
  isBulkEligible,
  type CaseAction,
  type CaseState,
} from "@/lib/case-state";
import { BaseProductTab } from "./base-product-tab";
import { ConfirmDialog, type ConfirmInput } from "./confirm-dialog";
import { EvidencePanel } from "./evidence-panel";
import { HistoryTab } from "./history-tab";
import { MatrixTab } from "./matrix-tab";
import { OutputsTab } from "./outputs-tab";
import { ProcessTab } from "./process-tab";
import { RequirementsTab } from "./requirements-tab";
import { BulkDialog, ReopenDialog, RequirementDialog } from "./small-dialogs";

type TabKey = "requirements" | "base" | "matrix" | "outputs" | "log" | "process";

function stamp(): string {
  const now = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`;
}

// 실제 검토 건(DB)일 때: 확정 이력을 DB에서 받아 시작하고, 확정·재사용 인정·다시 열기는 DB에 저장한 뒤에 화면에 반영한다.
export interface LiveCase {
  initialConfirmations: Confirmation[];
  initialReuseResetAt: number;
  documents: { side: string; file_name: string }[];
  testItemCount: number;
  persist: (action: CaseAction, state: CaseState) => Promise<void>;
  download: () => Promise<void>;
  reanalyze: () => Promise<void>; // 끝나면 바깥(LiveCase)이 새 판정으로 다시 그린다
}


// 검토 건 상세: 탭 6개와 오른쪽 근거 패널. 확정은 3 대조 결과에서 한다(IA.md 5절).
export function CaseWorkspace({
  item,
  initialRequirements,
  initialTab,
  live,
}: {
  item: ReviewCase;
  initialRequirements: Requirement[];
  initialTab: TabKey;
  live?: LiveCase;
}) {
  const [state, dispatch] = useReducer(caseReducer, {
    requirements: initialRequirements, confirmations: live?.initialConfirmations ?? [], reuseResetAt: live?.initialReuseResetAt,
  });
  const [failure, setFailure] = useState("");
  const [tab, setTab] = useState<TabKey>(initialTab);
  const [selectedId, setSelectedId] = useState<string | undefined>();
  const [panelOpen, setPanelOpen] = useState(false);
  const [confirmId, setConfirmId] = useState<string | undefined>();
  const [bulkOpen, setBulkOpen] = useState(false);
  const [reopenId, setReopenId] = useState<string | undefined>();
  const [reqDialog, setReqDialog] = useState<{ mode: "add" | "edit"; id?: string } | null>(null);
  const [notice, setNotice] = useState("");

  const isCarryOver = item.kind === "carry_over";
  const rows = activeRequirements(state);
  const confirmedCount = rows.filter((req) => confirmedVerdictOf(state, req.id)).length;
  // 다시 분석은 새 실행을 만든다. 예시 화면은 판정을 다시 내지 않고, 규칙대로 재사용 인정만 미입력으로 돌린다.
  // 실제 검토 건이면 먼저 저장하고, 저장이 되면 화면에 반영한다(저장 실패면 반영하지 않고 이유를 보인다).
  async function apply(action: CaseAction, message: string): Promise<boolean> {
    try {
      await live?.persist(action, state);
    } catch (reason) {
      setNotice("");
      setFailure(reason instanceof Error ? reason.message : String(reason));
      return false;
    }
    dispatch(action);
    setFailure("");
    setNotice(message);
    return true;
  }
  async function reanalyze() {
    if (live) {
      setFailure("");
      setNotice("다시 분석하는 중이에요. 지금 요구사항(고친 것·추가한 것 포함)으로 짝·판정·설명을 다시 해요. 보통 15~30초 걸려요.");
      try {
        await live.reanalyze();
      } catch (reason) {
        setNotice("");
        setFailure(reason instanceof Error ? reason.message : String(reason));
      }
      return;
    }
    dispatch({ type: "reanalyze" });
    setNotice("다시 분석했어요. 재사용 인정 값은 미입력으로 돌아갔어요(이전 값은 확정 이력에 남아요).");
  }
  const find = (id?: string) => state.requirements.find((req) => req.id === id);
  const selected = find(selectedId);

  const tabs: Array<[TabKey, string]> = [
    ["requirements", "1 요구"],
    ...(isCarryOver ? ([["base", "2 기반 제품"]] as Array<[TabKey, string]>) : []),
    ["matrix", "3 대조 결과"],
    ["outputs", "4 결과물"],
    ["log", "5 확정 이력"],
    ["process", "처리 과정"],
  ];

  function select(id: string) {
    setSelectedId(id);
    setPanelOpen(true);
  }

  async function confirmSingle(input: ConfirmInput) {
    if (!confirmId) return;
    if (await apply({ type: "confirm_single", requirementId: confirmId, ...input, at: stamp() }, `${confirmId} 판정을 확정했어요.`)) {
      setConfirmId(undefined);
    }
  }

  async function confirmBulk() {
    const ids = rows.filter((req) => isBulkEligible(state, req)).map((req) => req.id);
    const message = `충족 ${ids.length}건의 판정을 일괄 확정했어요. 재사용 인정은 건드리지 않았어요.`;
    if (await apply({ type: "confirm_bulk", requirementIds: ids, at: stamp() }, message)) setBulkOpen(false);
  }

  const eligible = rows.filter((req) => isBulkEligible(state, req));
  const bulkExcluded = rows.filter(
    (req) => req.verdict === "satisfied" && req.bulkExclude.length > 0 && !confirmedVerdictOf(state, req.id),
  );

  const panel = panelOpen && (
    <EvidencePanel
      requirement={selected}
      currentVerdict={selected ? currentVerdictOf(state, selected) : undefined}
      confirmed={selected ? Boolean(confirmedVerdictOf(state, selected.id)) : false}
      onConfirm={setConfirmId}
      onClose={() => setPanelOpen(false)}
    />
  );

  return (
    <>
      <PageHeader
        title={item.title}
        description={item.baseProduct ? `기반 제품: ${item.baseProduct}` : "같은 프로젝트의 요구 문서와 시험 문서를 대조해요."}
        action={<KindBadge kind={item.kind} />}
      />

      <div role="tablist" aria-label="검토 건 단계" className="mb-4 flex gap-1 overflow-x-auto whitespace-nowrap border-b border-line">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            role="tab"
            aria-selected={tab === key}
            onClick={() => setTab(key)}
            className={`h-11 shrink-0 border-b-2 px-4 text-[13px] ${
              tab === key ? "border-accent font-medium text-accent" : "border-transparent text-muted hover:text-fg"
            }`}
          >
            {label}
          </button>
        ))}
        <button
          onClick={() => setPanelOpen((open) => !open)}
          aria-pressed={panelOpen}
          className="ml-auto h-11 shrink-0 px-3 text-[13px] text-muted hover:text-fg"
        >
          {panelOpen ? "근거 닫기" : "근거 열기"}
        </button>
      </div>

      {failure && (
        <p role="alert" className="mb-3 flex items-center justify-between rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[var(--missing-fg)]">
          {failure}
          <button onClick={() => setFailure("")} className="ml-3 text-xs underline">
            닫기
          </button>
        </p>
      )}
      <div aria-live="polite" className="mb-3 min-h-0">
        {notice && (
          <p className="flex items-center justify-between rounded-md bg-[var(--ok-bg)] px-3 py-2 text-[var(--ok-fg)]">
            {notice}
            <button onClick={() => setNotice("")} className="ml-3 text-xs underline">
              닫기
            </button>
          </p>
        )}
      </div>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start">
        <div className="min-w-0 flex-1">
          {tab === "requirements" && (
            <RequirementsTab
              documents={live?.documents.filter((d) => d.side === "requirement").map((d) => d.file_name)}
              requirements={state.requirements}
              onAdd={() => setReqDialog({ mode: "add" })}
              onEdit={(id) => setReqDialog({ mode: "edit", id })}
              onToggleExclude={(id) => void apply({ type: "toggle_exclude", requirementId: id }, `${id}의 제외 표시를 바꿨어요.`)}
            />
          )}
          {tab === "base" && (
            <BaseProductTab
              baseProduct={item.baseProduct}
              live={live && { documents: live.documents.filter((d) => d.side === "test").map((d) => d.file_name), testItems: live.testItemCount }}
            />
          )}
          {tab === "matrix" && (
            <MatrixTab
              state={state}
              kind={item.kind}
              selectedId={selectedId}
              onSelect={select}
              onConfirm={setConfirmId}
              onBulk={() => setBulkOpen(true)}
              onReuse={(id, value) => void apply({ type: "record_reuse", requirementId: id, reuse: value, at: stamp() }, `${id} 재사용 인정을 기록했어요.`)}
              onNotice={setNotice}
              onExport={live ? () => void live.download().then(() => setNotice("Excel 결과물을 받았어요."), (reason: unknown) => setFailure(reason instanceof Error ? reason.message : String(reason))) : undefined}
              onReanalyze={() => void reanalyze()}
              panel={panel}
            />
          )}
          {tab === "outputs" && <OutputsTab state={state} onDownload={live?.download} />}
          {tab === "log" && <HistoryTab state={state} onReopen={(req) => setReopenId(req.id)} />}
          {tab === "process" && <ProcessTab confirmed={confirmedCount} total={rows.length} />}
        </div>
        {tab !== "matrix" && panel}
      </div>

      <ConfirmDialog requirement={find(confirmId)} onClose={() => setConfirmId(undefined)} onSubmit={confirmSingle} />
      <BulkDialog open={bulkOpen} eligible={eligible} excluded={bulkExcluded} onClose={() => setBulkOpen(false)} onConfirm={confirmBulk} />
      <ReopenDialog
        requirement={find(reopenId)}
        onClose={() => setReopenId(undefined)}
        onSubmit={async (note) => {
          if (!reopenId) return;
          const message = `${reopenId}을(를) 다시 열었어요. 새 판정을 확정해 주세요.`;
          if (await apply({ type: "reopen", requirementId: reopenId, note, at: stamp() }, message)) setReopenId(undefined);
        }}
      />
      <RequirementDialog
        mode={reqDialog?.mode ?? null}
        initial={reqDialog?.mode === "edit" ? (find(reqDialog.id)?.text ?? "") : ""}
        onClose={() => setReqDialog(null)}
        onSubmit={async (text) => {
          const action: CaseAction = reqDialog?.mode === "edit" && reqDialog.id
            ? { type: "edit_requirement", requirementId: reqDialog.id, text }
            : { type: "add_requirement", text };
          const message = action.type === "edit_requirement"
            ? `${action.requirementId}의 수정본을 만들었어요. 원본은 제외로 남아요.`
            : "요구사항을 추가했어요. 다시 분석하면 이 요구도 대조해요.";
          if (await apply(action, message)) setReqDialog(null);
        }}
      />
    </>
  );
}
