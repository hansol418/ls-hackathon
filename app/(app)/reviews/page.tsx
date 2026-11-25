import { Suspense } from "react";
import { CasesView } from "@/components/cases-view";

export const metadata = { title: "검토 건 · 요구↔시험 대조 도구" };

export default function CasesPage() {
  // useSearchParams를 쓰는 화면은 Suspense 안에 둔다(미리 만들어 둘 수 있게).
  return (
    <Suspense fallback={<p className="text-muted">불러오는 중…</p>}>
      <CasesView />
    </Suspense>
  );
}
