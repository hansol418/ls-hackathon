"use client";

import { useCallback, useEffect, useState } from "react";
import { stepsFromRun } from "@/lib/store/run-steps";
import { startAnalysis, uploadDocument } from "@/lib/store/supabase-analysis";
import { latestRun, type CaseDetail, type RunState } from "@/lib/store/supabase-cases";
import { useMe } from "../me-context";
import { UploadZone } from "../upload-zone";
import { StepList } from "./process-tab";

const POLL_MS = 1500; // engine-api.md 6: 분석을 기다리는 동안 1~2초마다 실행 기록을 읽는다

// 문서 올리기 → 분석 시작 → 단계 보기. 분석 요청은 끝날 때까지 기다리고, 그동안 analysis_runs.step_log를 읽어 단계를 띄운다.
export function AnalyzeFlow({ caseId, detail, onFinished }: { caseId: string; detail: CaseDetail; onFinished: () => void }) {
  const me = useMe();
  const [requirementFiles, setRequirementFiles] = useState<File[]>([]);
  const [testFiles, setTestFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState<"" | "upload" | "analyze">("");
  const [run, setRun] = useState<RunState | null>(detail.run);
  const [error, setError] = useState("");
  const uploaded = detail.documents.length > 0;
  const carryOver = detail.item.kind === "carry_over";
  const ready = uploaded || (requirementFiles.length === 1 && testFiles.length > 0);

  // 실행 기록이 진행 중이거나 막 끝났으면 올리기 화면으로 돌아가지 않는다.
  // 요청이 끝난 뒤 결과를 다시 불러오는 사이에 올리기 화면이 잠깐 보이던 깜박임(리허설 11/26)을 막는다.
  const polling = busy === "analyze" || run?.status === "running";
  const waiting = polling || run?.status === "succeeded";

  // 분석을 기다리는 동안 단계를 읽고, 판정 단계가 끝나면 바로 대조 결과로 넘긴다(설명은 뒤에 붙는다).
  useEffect(() => {
    if (!polling) return;
    let shown = false;
    const timer = window.setInterval(() => void latestRun(caseId).then((next) => {
      setRun(next);
      if (!shown && next?.stepLog.some((s) => s.step === "judge" && s.status === "done")) {
        shown = true;
        onFinished();
      }
    }).catch(() => undefined), POLL_MS);
    return () => window.clearInterval(timer);
  }, [polling, caseId, onFinished]);

  const start = useCallback(async () => {
    setError("");
    try {
      if (!uploaded) {
        setBusy("upload");
        const files = [...requirementFiles.map((file) => ({ file, side: "requirement" as const })), ...testFiles.map((file) => ({ file, side: "test" as const }))];
        for (const [index, item] of files.entries()) await uploadDocument({ caseId, ...item, index }, me);
      }
      setBusy("analyze");
      setRun({ id: "", status: "running", stepLog: [] });
      const result = await startAnalysis(caseId);
      setRun(await latestRun(caseId));
      if (!result.ok) throw new Error(result.message);
      onFinished();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy("");
    }
  }, [uploaded, requirementFiles, testFiles, caseId, me, onFinished]);

  if (run?.status === "failed" || waiting) {
    const status = run?.status === "failed" && !busy ? "분석이 멈췄어요."
      : run?.status === "succeeded" && !busy ? "분석이 끝났어요. 대조 결과를 불러오고 있어요."
      : "분석하고 있어요. 대조 결과는 보통 20초 안팎이면 떠요. 이 화면을 닫지 말아 주세요.";
    return (
      <div aria-live="polite" className="space-y-3">
        <p className="text-[13px] text-muted">{status}</p>
        <StepList steps={stepsFromRun(run)} />
        {error && <p role="alert" className="rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">{error}</p>}
        {!busy && run?.status === "failed" && (
          <button type="button" onClick={() => void start()} className="h-10 rounded-md border border-line bg-surface px-4 text-[13px] font-medium hover:border-accent">
            같은 문서로 다시 분석
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {uploaded ? (
        <p className="rounded-lg bg-accent-soft p-3 text-[13px] text-accent">
          올린 문서: {detail.documents.map((d) => d.file_name).join(", ")}. 분석을 시작하면 요구와 시험을 대조해요.
        </p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          <UploadZone title="요구 문서 (1개)" hint="고객이 준 요구사항 문서(Excel·Word·PDF)" onFiles={setRequirementFiles} />
          <UploadZone title={carryOver ? "기반 제품의 기존 시험 결과" : "시험 문서"}
            hint={carryOver ? `${detail.item.baseProduct ?? "기반 제품"}의 DVP&R(시험 결과 시트)` : "같은 프로젝트의 시험 계획·결과 문서"}
            onFiles={setTestFiles} />
        </div>
      )}
      {error && <p role="alert" className="rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">{error}</p>}
      <div className="flex items-center justify-end gap-3">
        {!ready && <p className="text-xs text-muted">요구 문서 1개와 시험 문서가 있어야 시작할 수 있어요.</p>}
        <button type="button" disabled={!ready || busy !== ""} onClick={() => void start()}
          className="h-11 rounded-xl bg-accent px-5 text-[14px] font-semibold text-on-accent disabled:opacity-40">
          {busy === "upload" ? "문서 올리는 중…" : "분석 시작"}
        </button>
      </div>
    </div>
  );
}
