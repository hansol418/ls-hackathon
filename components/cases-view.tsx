"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { mockCases, totalOf } from "@/lib/mock-data";
import type { CaseKind, ReviewCase, Verdict } from "@/lib/types";
import { VERDICT_META } from "./verdict";
import { CaseTable } from "./case-table";
import { PageHeader } from "./card";
import { PlusIcon } from "./icons";
import { NewCaseDialog, type NewCaseInput } from "./new-case-dialog";
import { addNewCase, loadNewCases, newCaseId } from "@/lib/new-cases";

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

// REV-01: 검토 건 목록. 종류·확정 상태로 거르고 이름으로 찾는다. 새로 만든 건은 이 화면에서만 보인다(예시).
// 주소의 조건이 바뀌면(상단 검색 등) 화면을 새로 만들어 다시 읽는다.
export function CasesView() {
  const searchParams = useSearchParams();
  return <CasesList key={searchParams.toString()} />;
}

function CasesList() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [cases, setCases] = useState<ReviewCase[]>(mockCases);
  // 이 브라우저에서 만든 검토 건을 화면이 뜬 뒤에 붙인다(서버와 처음 모양을 같게 맞추려는 것).
  useEffect(() => {
    /* eslint-disable react-hooks/set-state-in-effect */
    setCases([...loadNewCases().map((entry) => entry.item), ...mockCases]);
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);
  const [filter, setFilter] = useState<Filter>(searchParams.get("status") === "pending" ? "pending" : "all");
  // 홈 숫자 카드에서 넘어오면 그 판정이 있는 검토 건만 보인다(IA HOME-01).
  const verdictParam = searchParams.get("verdict");
  const [verdict, setVerdict] = useState<VerdictFilter | null>(
    verdictParam === "gap" || (verdictParam && verdictParam in VERDICT_META) ? (verdictParam as VerdictFilter) : null,
  );
  const [query, setQuery] = useState(searchParams.get("q") ?? "");
  const [dialogOpen, setDialogOpen] = useState(searchParams.get("new") === "1");

  function create(input: NewCaseInput) {
    const next: ReviewCase = {
      id: newCaseId(),
      title: input.title,
      kind: input.kind,
      baseProduct: input.baseProduct,
      counts: { satisfied: 0, partial: 0, missing: 0, needs_review: 0 },
      confirmed: 0,
      updatedAt: new Date().toISOString().slice(0, 10),
    };
    addNewCase(next);
    setCases((prev) => [next, ...prev]);
    setDialogOpen(false);
    router.push(`/reviews/${next.id}`);
  }

  const visible = cases.filter((item) => {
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

      <CaseTable cases={visible} />

      <NewCaseDialog open={dialogOpen} onClose={() => setDialogOpen(false)} onCreate={create} />
    </>
  );
}
