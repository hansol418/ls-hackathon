"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { confirmationRows } from "@/lib/store/confirmation-rows";
import { downloadOutputs, startReanalysis } from "@/lib/store/supabase-analysis";
import { requirementChange } from "@/lib/store/requirement-rows";
import { latestRun, loadCase, saveConfirmations, saveRequirementChange, type CaseDetail } from "@/lib/store/supabase-cases";
import type { CaseAction, CaseState } from "@/lib/case-state";
import { PageHeader } from "../card";
import { useMe } from "../me-context";
import { KindBadge } from "../verdict";
import { CaseWorkspace } from "./case-workspace";
import { AnalyzeFlow } from "./analyze-flow";

// 저장된 검토 건(DB 번호) 화면: 분석 전이면 문서 올리기·분석, 분석이 끝났으면 대조 결과(확정은 DB에 저장). engine-api.md 순서 2~6.
export function LiveCase({ id }: { id: string }) {
  const me = useMe();
  const [detail, setDetail] = useState<CaseDetail | null | undefined>(undefined);
  const [error, setError] = useState("");

  const reload = useCallback(() => {
    loadCase(id)
      .then((next) => {
        setDetail(next);
        setError("");
      })
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : String(reason)));
  }, [id]);

  useEffect(() => {
    reload();
  }, [reload]);

  if (error) return <p role="alert" className="rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[var(--missing-fg)]">{error}</p>;
  if (detail === undefined) return <p role="status" className="py-16 text-center text-muted">검토 건을 불러오는 중…</p>;
  if (detail === null) {
    return (
      <>
        <PageHeader title="검토 건을 찾지 못했어요" description="지워졌거나 내 검토 건이 아니에요." />
        <Link href="/reviews" className="text-accent underline">검토 건 목록으로</Link>
      </>
    );
  }
  if (!detail.resultRunId) {
    return (
      <>
        <PageHeader title={detail.item.title} description="문서를 올리면 요구와 시험을 대조해요." action={<KindBadge kind={detail.item.kind} />} />
        <AnalyzeFlow caseId={id} detail={detail} onFinished={reload} />
      </>
    );
  }

  const live = {
    initialConfirmations: detail.confirmations,
    initialReuseResetAt: detail.reuseResetAt,
    documents: detail.documents,
    testItemCount: detail.testItemCount,
    persist: async (action: CaseAction, state: CaseState) => {
      const change = requirementChange(action, state, detail.refs, { userId: me.id, caseId: id, now: new Date().toISOString() });
      if (change) return saveRequirementChange(change, detail.refs);
      return saveConfirmations(confirmationRows(action, detail.refs, me.id));
    },
    download: () => downloadOutputs(id, detail.item.title),
    reanalyze: async () => {
      const result = await startReanalysis(id);
      if (!result.ok) throw new Error(result.message);
      reload();
    },
  };
  const lastFailed = detail.run?.status === "failed" ? detail.run.stepLog.find((s) => s.status === "failed") : undefined;
  const explaining = detail.run?.status === "running" && detail.run.id === detail.resultRunId;
  return (
    <>
      {lastFailed && (
        <p role="alert" className="mb-3 rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">
          마지막 다시 분석이 실패해 이전 결과를 보여 줘요({(lastFailed as { error?: string }).error ?? lastFailed.step}). 잠시 뒤 다시 분석을 눌러 주세요.
        </p>
      )}
      {explaining && <ExplainingNotice caseId={id} onDone={reload} />}
      {/* 다시 분석이 끝나면 새 판정으로 처음부터 그린다(화면 상태는 실행마다 새로) */}
      <CaseWorkspace key={`${detail.resultRunId}-${explaining ? "explaining" : "done"}`} item={detail.item} initialRequirements={detail.requirements} initialTab="matrix" live={live} />
    </>
  );
}

// 판정이 끝나 표는 띄웠고 설명(빠진 조건의 위험·보완 시험)은 아직 붙는 중. 끝나면 다시 읽어 설명까지 보인다.
function ExplainingNotice({ caseId, onDone }: { caseId: string; onDone: () => void }) {
  useEffect(() => {
    const timer = window.setInterval(() => void latestRun(caseId).then((run) => {
      if (run && run.status !== "running") onDone();
    }).catch(() => undefined), 2000);
    return () => window.clearInterval(timer);
  }, [caseId, onDone]);
  return (
    <p role="status" className="mb-3 rounded-md bg-accent-soft px-3 py-2 text-[13px] text-accent">
      판정은 끝났어요. 빠진 조건의 설명·위험·보완 시험을 붙이는 중이에요(보통 10초 안). 확정은 지금 해도 돼요.
    </p>
  );
}
