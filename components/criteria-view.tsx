"use client";

import { useState } from "react";
import { CONDITION_KEY_LABEL, PART_FAMILY_LABEL, formatCriteriaRange, sourceHost, unitLabel } from "@/lib/criteria-format";
import { LEVEL_LABEL, type EvidenceLevel } from "@/lib/mock-admin";
import { listCriteria } from "@/lib/store/supabase-admin";
import { PageHeader } from "./card";
import { useFetched } from "./use-fetched";

const LEVEL_STYLE: Record<EvidenceLevel, { fg: string; bg: string }> = {
  confirmed: { fg: "var(--ok-fg)", bg: "var(--ok-bg)" },
  researched: { fg: "var(--partial-fg)", bg: "var(--partial-bg)" },
  assumed: { fg: "var(--review-fg)", bg: "var(--review-bg)" },
};

// ADM-02 판정 기준표: 로그인한 모두가 읽기만 할 수 있다. 값은 정현이 시드로 넣는다.
export function CriteriaView() {
  const [query, setQuery] = useState("");
  const text = query.trim();
  // 시드 순서가 조항별로 묶여 있으므로 걸러도 같은 조항의 조건은 이어서 보인다.
  const { data, error } = useFetched(listCriteria);
  const rows = (data ?? []).filter((row) =>
    [PART_FAMILY_LABEL[row.partFamily] ?? row.partFamily, row.standard, row.clause, row.conditionKey, CONDITION_KEY_LABEL[row.conditionKey] ?? ""].some(
      (value) => value.includes(text),
    ),
  );

  return (
    <>
      <PageHeader
        title="판정 기준표"
        eyebrow="기준"
        description="판정에 쓰는 시험 조건 기준값이에요. 읽기만 할 수 있고, 값은 정현 님이 넣어요."
      />
      <section className="mb-4 grid gap-3 card p-4 sm:grid-cols-3" aria-label="기준표 정보">
        <div>
          <p className="text-xs text-muted">버전</p>
          <p className="num font-medium">{data?.[0]?.version ?? (error ? "-" : "불러오는 중…")}</p>
          <p className="mt-0.5 text-xs text-muted">정현 님 시드(GER-M100ST) 기준이에요</p>
        </div>
        <div>
          <p className="text-xs text-muted">권한</p>
          <p className="font-medium">읽기 전용</p>
          <p className="mt-0.5 text-xs text-muted">값은 정현 님이 시드로 넣고, 바뀌면 새 버전으로 추가돼요</p>
        </div>
        <div>
          <p className="text-xs text-muted">근거 수준</p>
          <p className="mt-1 flex flex-wrap gap-1.5">
            {(Object.keys(LEVEL_STYLE) as EvidenceLevel[]).map((key) => (
              <span
                key={key}
                className="rounded-md px-2 py-0.5 text-xs font-medium"
                style={{ color: LEVEL_STYLE[key].fg, background: LEVEL_STYLE[key].bg }}
              >
                {LEVEL_LABEL[key]}
              </span>
            ))}
          </p>
          <p className="mt-1 text-xs text-muted">확인=원문 대조, 조사=요약만 봄, 가정=공개값 없음(판정에 쓰기 전에 원문 확인)</p>
        </div>
      </section>

      <input
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="부품군, 규격, 조건으로 찾기"
        aria-label="판정 기준표에서 찾기"
        className="mb-3 h-9 w-72 max-w-full rounded-md border border-line bg-surface px-3 text-[13px]"
      />

      {error && (
        <p role="alert" className="mb-3 rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">{error}</p>
      )}
      <div className="overflow-x-auto card">
        <table className="w-full min-w-[980px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 whitespace-nowrap px-4 font-medium">부품군</th>
              <th className="h-10 px-4 font-medium">규격·출처</th>
              <th className="h-10 px-4 font-medium">조항</th>
              <th className="h-10 px-4 font-medium">조건</th>
              <th className="h-10 px-4 text-right font-medium">기준값</th>
              <th className="h-10 px-4 font-medium">단위</th>
              <th className="h-10 px-4 font-medium">근거 수준</th>
              <th className="h-10 px-4 font-medium">판</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={8} className="h-28 text-center text-muted">
                  {data === null && !error
                    ? "판정 기준표를 불러오는 중…"
                    : text
                      ? `"${text}"에 맞는 기준이 없어요. 부품군(EV 릴레이), 규격, 조건 이름으로 다시 찾아 보세요.`
                      : "판정 기준표가 아직 비어 있어요."}
                </td>
              </tr>
            )}
            {rows.map((row, index) => {
              const firstOfClause = index === 0 || rows[index - 1].clause !== row.clause;
              return (
                <tr key={row.id} className={`border-b border-line last:border-b-0 ${firstOfClause && index > 0 ? "border-t-2" : ""}`}>
                  <td className="h-10 whitespace-nowrap px-4">{PART_FAMILY_LABEL[row.partFamily] ?? row.partFamily}</td>
                  <td className="px-4 py-2">
                    {row.standard}
                    {row.sourceUrl && (
                      <a href={row.sourceUrl} target="_blank" rel="noreferrer" className="block text-[11px] text-muted underline">
                        {sourceHost(row.sourceUrl)}
                      </a>
                    )}
                  </td>
                  <td className="px-4 py-2 text-xs text-muted">{firstOfClause ? row.clause : ""}</td>
                  <td className="px-4 py-2 font-medium">
                    {CONDITION_KEY_LABEL[row.conditionKey] ?? row.conditionKey}
                    <span className="block text-[11px] font-normal text-muted">{row.conditionKey}</span>
                  </td>
                  <td className="num px-4 py-2 text-right">{formatCriteriaRange(row)}</td>
                  <td className="px-4 py-2 text-muted">{unitLabel(row.unit)}</td>
                  <td className="px-4 py-2">
                    <span
                      className="rounded-md px-2 py-0.5 text-xs font-medium"
                      style={{ color: LEVEL_STYLE[row.level].fg, background: LEVEL_STYLE[row.level].bg }}
                    >
                      {LEVEL_LABEL[row.level]}
                    </span>
                  </td>
                  <td className="num px-4 py-2 text-muted">{row.version}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}
