"use client";

import { useState } from "react";
import { LEVEL_LABEL, mockCriteria, type EvidenceLevel } from "@/lib/mock-admin";
import { PageHeader } from "./card";

const LEVEL_STYLE: Record<EvidenceLevel, { fg: string; bg: string }> = {
  confirmed: { fg: "var(--ok-fg)", bg: "var(--ok-bg)" },
  researched: { fg: "var(--partial-fg)", bg: "var(--partial-bg)" },
  assumed: { fg: "var(--review-fg)", bg: "var(--review-bg)" },
};

// ADM-02 판정 기준표: 로그인한 모두가 읽기만 할 수 있다. 값은 정현이 시드로 넣는다.
export function CriteriaView() {
  const [query, setQuery] = useState("");
  const rows = mockCriteria.filter((row) =>
    [row.partGroup, row.standard, row.conditionKey].some((text) => text.includes(query.trim())),
  );

  return (
    <>
      <PageHeader
        title="판정 기준표"
        description="판정에 쓰는 시험 조건 기준값이에요. 읽기만 할 수 있고, 값은 정현 님이 넣어요."
      />
      <p className="mb-3 rounded-md bg-bg p-3 text-xs text-muted">
        아래 값은 화면 모양을 보여 주려는 <strong>예시</strong>예요. 근거 수준은 확인(원문을 열어 대조) / 조사(요약만 봄) /
        가정(공개된 값 없음)이고, 가정 값은 판정에 쓰기 전에 원문을 확인해야 해요.
      </p>

      <input
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="부품군, 규격, 조건으로 찾기"
        aria-label="판정 기준표에서 찾기"
        className="mb-3 h-9 w-72 max-w-full rounded-md border border-line bg-surface px-3 text-[13px]"
      />

      <div className="overflow-x-auto rounded-lg border border-line bg-surface">
        <table className="w-full min-w-[820px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 px-4 font-medium">부품군</th>
              <th className="h-10 px-4 font-medium">규격·출처</th>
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
                <td colSpan={7} className="h-24 text-center text-muted">
                  찾는 기준이 없어요.
                </td>
              </tr>
            )}
            {rows.map((row) => (
              <tr key={row.id} className="border-b border-line last:border-b-0">
                <td className="h-10 px-4">{row.partGroup}</td>
                <td className="px-4 py-2">
                  {row.standard}
                  <span className="block text-[11px] text-muted">{row.source}</span>
                </td>
                <td className="px-4 py-2 font-medium">{row.conditionKey}</td>
                <td className="num px-4 py-2 text-right">{row.range}</td>
                <td className="px-4 py-2 text-muted">{row.unit}</td>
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
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
