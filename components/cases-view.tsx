"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { totalOf } from "@/lib/mock-data";
import { createCase } from "@/lib/store/supabase-cases";
import type { CaseKind, ReviewCase, Verdict } from "@/lib/types";
import { VERDICT_META } from "./verdict";
import { CaseTable } from "./case-table";
import { PageHeader } from "./card";
import { PlusIcon } from "./icons";
import { NewCaseDialog, type NewCaseInput } from "./new-case-dialog";
import { useMe } from "./me-context";
import { useMyCases } from "./use-my-cases";

type Filter = "all" | CaseKind | "pending";
// 홈의 "빠진 곳" 카드에서 넘어오면 부분 검증 또는 누락이 있는 건만 보인다.
type VerdictFilter = Verdict | "gap";
const GAP_LABEL = "부분 검증·누락";

const FILTERS: Array<[Filter, string]> = [
  ["all", "전체"],
  ["carry_over", "(나) 기존 결과 재사용"],
  ["same_project", "(가) 같은 프로젝트"],
  ["pending", "확정 대기"],
];

// REV-01: 내 검토 건 목록(DB). 종류·확정 상태로 거르고 이름으로 찾는다. 새 검토 건은 DB에 저장하고 그 화면으로 간다.
// 주소의 조건이 바뀌면(상단 검색 등) 화면을 새로 만들어 다시 읽는다.
export function CasesView() {
  const searchParams = useSearchParams();
  return <CasesList key={searchParams.toString()} />;
}

function CasesList() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const me = useMe();
  const { cases, error } = useMyCases();
  const [createError, setCreateError] = useState("");
  const [filter, setFilter] = useState<Filter>(searchParams.get("status") === "pending" ? "pending" : "all");
  // 홈 숫자 카드에서 넘어오면 그 판정이 있는 검토 건만 보인다(IA HOME-01).
  const verdictParam = searchParams.get("verdict");
  const [verdict, setVerdict] = useState<VerdictFilter | null>(
    verdictParam === "gap" || (verdictParam && verdictParam in VERDICT_META) ? (verdictParam as VerdictFilter) : null,
  );
  const [query, setQuery] = useState(searchParams.get("q") ?? "");
  const [dialogOpen, setDialogOpen] = useState(searchParams.get("new") === "1");

  async function create(input: NewCaseInput) {
    try {
      const id = await createCase(input, me);
      setDialogOpen(false);
      router.push(`/reviews/${id}`);
    } catch (reason) {
      setDialogOpen(false);
      setCreateError(reason instanceof Error ? reason.message : String(reason));
    }
  }

  const visible = (cases ?? []).filter((item: ReviewCase) => {
    if (query && !item.title.includes(query.trim())) return false;
    if (verdict === "gap" && item.counts.partial + item.counts.missing === 0) return false;
    if (verdict && verdict !== "gap" && item.counts[verdict] === 0) return false;
    if (filter === "pending") return item.confirmed < totalOf(item.counts);
    return filter === "all" || item.kind === filter;
  });

  return (
    <>
      <PageHeader
        title="검토 건"
        eyebrow="업무"
        description="종류를 고르고 문서를 올려 요구와 시험을 대조합니다."
        action={
          <button
            type="button"
            onClick={() => setDialogOpen(true)}
            className="inline-flex h-10 items-center gap-1.5 rounded-md bg-accent px-4 font-medium text-on-accent hover:opacity-90"
          >
            <PlusIcon width={16} height={16} />새 검토 건
          </button>
        }
      />

      <div className="mb-3 flex flex-wrap items-center gap-2">
        {FILTERS.map(([value, label]) => (
          <button
            key={value}
            type="button"
            onClick={() => setFilter(value)}
            aria-pressed={filter === value}
            className={`h-9 rounded-full border px-3 text-[13px] ${
              filter === value
                ? "border-accent bg-accent-soft font-medium text-accent"
                : "border-line text-muted hover:text-fg"
            }`}
          >
            {label}
          </button>
        ))}
        {verdict && (
          <button
            type="button"
            onClick={() => setVerdict(null)}
            aria-label={`${verdict === "gap" ? GAP_LABEL : VERDICT_META[verdict].label} 필터 해제`}
            className="inline-flex h-9 items-center gap-1 rounded-full border border-line bg-surface px-3 text-[13px]"
            style={{ color: verdict === "gap" ? undefined : VERDICT_META[verdict].fg }}
          >
            {verdict === "gap" ? null : VERDICT_META[verdict].icon}
            {verdict === "gap" ? GAP_LABEL : VERDICT_META[verdict].label}이 있는 건 ✕
          </button>
        )}
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="이름으로 찾기"
          aria-label="검토 건 이름으로 찾기"
          className="ml-auto h-9 w-48 rounded-md border border-line bg-surface px-3 text-[13px]"
        />
      </div>

      {(error || createError) && (
        <p role="alert" className="mb-3 rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">{createError || error}</p>
      )}
      {cases === null && !error ? (
        <p role="status" className="py-12 text-center text-muted">검토 건을 불러오는 중…</p>
      ) : cases?.length === 0 ? (
        <p className="rounded-lg border border-dashed border-line bg-surface p-8 text-center text-muted">
          아직 검토 건이 없어요. 오른쪽 위 &quot;새 검토 건&quot;으로 만들고 문서를 올려 보세요.
        </p>
      ) : (
        <CaseTable cases={visible} />
      )}

      <NewCaseDialog open={dialogOpen} onClose={() => setDialogOpen(false)} onCreate={create} />
    </>
  );
}
