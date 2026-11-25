import { exampleBaseDocs } from "@/lib/requirements-data";
import { UploadZone } from "../upload-zone";
import { UploadedDocs } from "./uploaded-docs";

// REV-02b 2 기반 제품((나)만): 기반 제품 이름을 적고, 그 제품의 기존 시험 결과를 이 검토 건에 올린다.
// live가 있으면(실제 검토 건) 올린 시험 문서와 읽은 시험 항목 수를 보인다.
export function BaseProductTab({ baseProduct, live }: { baseProduct?: string; live?: { documents: string[]; testItems: number } }) {
  const items = live ? live.testItems : exampleBaseDocs.reduce((sum, doc) => sum + doc.items, 0);
  const documentCount = live ? live.documents.length : exampleBaseDocs.length;

  return (
    <div className="space-y-4">
      <section className="card p-4">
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

      {live ? (
        <UploadedDocs title="기존 시험 결과" names={live.documents} />
      ) : (
      <UploadZone
        title="기존 시험 결과"
        hint="기반 제품의 시험 문서(DVP&R, 성적서)를 올려요. 올린 뒤에는 문서·버전·시험 항목 수 요약으로 기반 제품이 맞는지 확인해요."
        initial={exampleBaseDocs.map((doc) => ({
          name: doc.name,
          sizeMb: 0.3,
          state: "ok" as const,
          message: `${doc.version} · 시험 항목 ${doc.items}개를 읽었어요.`,
        }))}
      />
      )}

      <p className="num card p-4 text-sm">
        요약: 문서 {documentCount}개, 시험 항목 {items}개. 이 요약을 보고 기반 제품이 맞는지 확인해요.
      </p>
    </div>
  );
}
