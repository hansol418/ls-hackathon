import { exampleBaseDocs } from "@/lib/requirements-data";

// REV-02b 2 기반 제품((나)만): 기반 제품 이름을 적고, 그 제품의 기존 시험 결과를 이 검토 건에 올린다.
export function BaseProductTab({ baseProduct }: { baseProduct?: string }) {
  const items = exampleBaseDocs.reduce((sum, doc) => sum + doc.items, 0);

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-line bg-surface p-4">
        <label className="block text-xs text-muted">
          기반 제품 이름
          <input
            readOnly
            value={baseProduct ?? ""}
            className="mt-1 h-10 w-full max-w-sm rounded-md border border-line bg-bg px-3 text-fg"
          />
        </label>
        <p className="mt-2 text-xs text-muted">
          기반 제품은 이름으로 적고, 그 제품의 기존 시험 결과는 이 검토 건에 시험 문서로 올려요.
        </p>
      </section>

      <section className="rounded-lg border border-line bg-surface p-4">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[15px] font-semibold">올린 기존 시험 결과</h2>
          <button type="button" disabled className="h-9 rounded-md border border-line px-3 text-muted opacity-60">
            문서 올리기
          </button>
        </div>
        <ul className="divide-y divide-line">
          {exampleBaseDocs.map((doc) => (
            <li key={doc.name} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <span className="font-medium">{doc.name}</span>
              <span className="num text-xs text-muted">
                {doc.version} · 시험 항목 {doc.items}개
              </span>
            </li>
          ))}
        </ul>
        <p className="num mt-3 rounded-md bg-bg p-3 text-sm">
          요약: 문서 {exampleBaseDocs.length}개, 시험 항목 {items}개. 이 요약을 보고 기반 제품이 맞는지 확인해요.
        </p>
      </section>
    </div>
  );
}
