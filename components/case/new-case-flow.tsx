"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { exampleRequirements } from "@/lib/requirements-data";
import { loadNewCases, markAnalyzed, type StoredCase } from "@/lib/new-cases";
import type { VerdictCounts } from "@/lib/types";
import { PageHeader } from "../card";
import { UploadZone } from "../upload-zone";
import { KindBadge } from "../verdict";
import { CaseWorkspace } from "./case-workspace";
import { EXAMPLE_STEPS, StepList, type Step } from "./process-tab";

// 새로 만든 검토 건의 예시 흐름: 문서 올리기 → 분석(진행 단계) → 결과. 올린 파일은 읽지 않고, 결과는 예시 요구사항이다.
// 실제 연결 때는 이 흐름이 문서 저장 → /api/py/cases/{id}/analyze → 결과 읽기로 바뀐다(docs/engine-api.md).
const STEP_MS = 900;

function exampleCounts(): VerdictCounts {
  const counts: VerdictCounts = { satisfied: 0, partial: 0, missing: 0, needs_review: 0 };
  for (const req of exampleRequirements) counts[req.verdict] += 1;
  return counts;
}

function stepsAt(done: number): Step[] {
  return EXAMPLE_STEPS.map((step, index) => ({
    ...step,
    state: index < done ? "done" : index === done ? "running" : "waiting",
    detail: index < done ? step.detail : index === done ? "진행 중이에요" : "기다리는 중",
  }));
}

function Upload({ item, onStart }: { item: StoredCase["item"]; onStart: () => void }) {
  const [requirementReady, setRequirementReady] = useState(false);
  const [testReady, setTestReady] = useState(false);
  const carryOver = item.kind === "carry_over";
  const ready = requirementReady && testReady;

  return (
    <div className="space-y-4">
      <p className="rounded-lg bg-accent-soft p-3 text-[13px] text-accent">
        예시 화면이라 올린 파일은 읽지 않고 서버로 보내지도 않아요. 형식과 용량만 확인하고, 분석 결과는 예시 요구사항으로 보여 줘요.
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        <UploadZone title="요구 문서" hint="고객이 준 요구사항 문서(Excel·Word·PDF)" onReady={setRequirementReady} />
        <UploadZone
          title={carryOver ? "기반 제품의 기존 시험 결과" : "시험 문서"}
          hint={carryOver ? `${item.baseProduct ?? "기반 제품"}의 DVP&R(시험 결과 시트)` : "같은 프로젝트의 시험 계획·결과 문서"}
          onReady={setTestReady}
        />
      </div>
      <div className="flex items-center justify-end gap-3">
        {!ready && <p className="text-xs text-muted">두 칸 모두 읽을 수 있는 파일이 있어야 시작할 수 있어요.</p>}
        <button
          type="button"
          disabled={!ready}
          onClick={onStart}
          className="h-11 rounded-xl bg-accent px-5 text-[14px] font-semibold text-on-accent disabled:opacity-40"
        >
          분석 시작
        </button>
      </div>
    </div>
  );
}

function Running({ onDone }: { onDone: () => void }) {
  const [done, setDone] = useState(0);
  useEffect(() => {
    if (done >= EXAMPLE_STEPS.length) {
      onDone();
      return;
    }
    const timer = window.setTimeout(() => setDone((value) => value + 1), STEP_MS);
    return () => window.clearTimeout(timer);
  }, [done, onDone]);
  return (
    <div aria-live="polite" className="space-y-3">
      <p className="text-[13px] text-muted">분석하고 있어요(예시라 단계만 보여 줘요).</p>
      <StepList steps={stepsAt(done)} />
    </div>
  );
}

export function NewCaseFlow({ id }: { id: string }) {
  const [stored, setStored] = useState<StoredCase | null | undefined>(undefined);
  const [phase, setPhase] = useState<"upload" | "running">("upload");

  // 저장된 값은 화면이 뜬 뒤에 읽는다(서버와 처음 모양을 같게 맞추려는 것).
  useEffect(() => {
    /* eslint-disable react-hooks/set-state-in-effect */
    setStored(loadNewCases().find((entry) => entry.item.id === id) ?? null);
    /* eslint-enable react-hooks/set-state-in-effect */
  }, [id]);

  const finish = useCallback(() => {
    const counts = exampleCounts();
    markAnalyzed(id, counts);
    setStored((prev) => (prev ? { analyzed: true, item: { ...prev.item, counts } } : prev));
  }, [id]);

  if (stored === undefined) return <p className="text-muted">불러오는 중…</p>;
  if (stored === null) {
    return (
      <>
        <PageHeader title="검토 건을 찾을 수 없어요" description="이 브라우저에서 만든 검토 건만 열 수 있어요(예시 화면)." />
        <Link href="/reviews" className="text-accent underline">
          검토 건 목록으로
        </Link>
      </>
    );
  }
  if (stored.analyzed) return <CaseWorkspace item={stored.item} initialRequirements={exampleRequirements} initialTab="matrix" />;

  return (
    <>
      <PageHeader
        title={stored.item.title}
        description={phase === "upload" ? "문서를 올리면 요구와 시험을 대조해요." : "잠시만 기다려 주세요."}
        action={<KindBadge kind={stored.item.kind} />}
      />
      {phase === "upload" ? <Upload item={stored.item} onStart={() => setPhase("running")} /> : <Running onDone={finish} />}
    </>
  );
}
