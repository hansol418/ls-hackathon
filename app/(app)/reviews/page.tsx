import { APP_NAME } from "@/lib/app-name";
import { Suspense } from "react";
import { CasesView } from "@/components/cases-view";
import { ResearcherOnly } from "@/components/researcher-only";

export const metadata = { title: `검토 건 · ${APP_NAME}` };

export default function CasesPage() {
  // useSearchParams를 쓰는 화면은 Suspense 안에 둔다(미리 만들어 둘 수 있게).
  return (
    <Suspense fallback={<p className="text-muted">불러오는 중…</p>}>
      <ResearcherOnly>
        <CasesView />
      </ResearcherOnly>
    </Suspense>
  );
}
