"use client";

import type { Requirement } from "@/lib/types";
import { PlusIcon } from "../icons";

function originLabel(req: Requirement): string {
  if (req.supersedes) return `수정본 (${req.supersedes} 고침)`;
  return req.origin === "manual" ? "연구원 추가" : "AI가 뽑음";
}

// REV-02a 1 요구: 요구 문서를 올리고, AI가 뽑은 요구사항을 연구원이 추가·수정·제외한다.
export function RequirementsTab({
  requirements,
  onAdd,
  onEdit,
  onToggleExclude,
}: {
  requirements: Requirement[];
  onAdd: () => void;
  onEdit: (id: string) => void;
  onToggleExclude: (id: string) => void;
}) {
  const active = requirements.filter((item) => !item.excluded).length;

  return (
    <div className="space-y-4">
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-dashed border-line bg-surface p-4">
        <div>
          <p className="font-medium">고객 A 요구 문서.docx</p>
          <p className="text-xs text-muted">
            문서를 올리면 AI가 요구사항을 뽑아요. 이 화면은 예시라 올리기는 동작하지 않아요.
          </p>
        </div>
        <button type="button" disabled className="h-10 rounded-md border border-line px-4 text-muted opacity-60">
          문서 올리기
        </button>
      </section>

      <div className="flex items-center justify-between">
        <p className="num text-sm text-muted">
          요구사항 {active}개 (제외한 것 {requirements.length - active}개)
        </p>
        <button
          type="button"
          onClick={onAdd}
          className="inline-flex h-10 items-center gap-1.5 rounded-md border border-line px-3 hover:bg-bg"
        >
          <PlusIcon width={16} height={16} />
          요구사항 추가
        </button>
      </div>

      <div className="overflow-x-auto rounded-lg border border-line bg-surface">
        <table className="w-full min-w-[640px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 w-16 px-4 font-medium">번호</th>
              <th className="h-10 px-4 font-medium">요구사항</th>
              <th className="h-10 px-4 font-medium">출처</th>
              <th className="h-10 px-4 text-right font-medium">작업</th>
            </tr>
          </thead>
          <tbody>
            {requirements.map((req) => (
              <tr key={req.id} className={`border-b border-line last:border-b-0 ${req.excluded ? "opacity-50" : ""}`}>
                <td className="num h-10 px-4 font-medium">{req.id}</td>
                <td className="px-4 py-2">
                  <span className={req.excluded ? "line-through" : ""}>{req.text}</span>
                  {req.excluded && <span className="ml-2 text-xs text-muted">제외됨(기록은 남아요)</span>}
                </td>
                <td className="px-4 py-2 text-muted">{originLabel(req)}</td>
                <td className="px-4 py-2 text-right">
                  <button
                    type="button"
                    onClick={() => onEdit(req.id)}
                    disabled={req.excluded}
                    className="h-9 rounded-md px-2 text-accent hover:bg-accent-soft disabled:opacity-40"
                  >
                    수정
                  </button>
                  <button
                    type="button"
                    onClick={() => onToggleExclude(req.id)}
                    className="h-9 rounded-md px-2 text-muted hover:bg-bg"
                  >
                    {req.excluded ? "다시 포함" : "제외"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-muted">
        AI가 뽑은 원본은 고치지 않고 남겨요. 수정하면 원본은 제외 표시되고 수정본이 새 행으로 생겨요.
      </p>
    </div>
  );
}
