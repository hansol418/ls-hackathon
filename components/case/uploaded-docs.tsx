// 실제 검토 건에서 올린 문서(읽기만). 문서를 바꾸려면 검토 건을 새로 만든다(다시 분석은 지금 요구·시험으로만 한다).
export function UploadedDocs({ title, names, summary }: { title: string; names: string[]; summary?: string }) {
  return (
    <section className="card p-4">
      <h2 className="text-[15px] font-semibold">{title}</h2>
      {names.length === 0 ? (
        <p className="mt-2 text-[13px] text-muted">올린 문서가 없어요.</p>
      ) : (
        <ul className="mt-2 divide-y divide-line rounded-md border border-line">
          {names.map((name) => (
            <li key={name} className="flex items-center gap-2 px-3 py-2 text-[13px]">
              <span aria-hidden="true" style={{ color: "var(--ok-fg)" }}>●</span>
              {name}
            </li>
          ))}
        </ul>
      )}
      <p className="mt-2 text-xs text-muted">{summary ?? "문서를 바꾸려면 검토 건을 새로 만들어 올려 주세요."}</p>
    </section>
  );
}
