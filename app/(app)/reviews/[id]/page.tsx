import { notFound } from "next/navigation";
import { Suspense } from "react";
import { CaseWorkspace } from "@/components/case/case-workspace";
import { ResearcherOnly } from "@/components/researcher-only";
import { PageHeader } from "@/components/card";
import { exampleRequirements } from "@/lib/requirements-data";
import { NewCaseFlow } from "@/components/case/new-case-flow";
import { LiveCase } from "@/components/case/live-case";
import { caseIdFromPath } from "@/lib/chatbot/chat-rules";
import { getCase, mockCases } from "@/lib/mock-data";
import { NEW_CASE_PREFIX } from "@/lib/new-cases";

export function generateStaticParams() {
  return mockCases.map((item) => ({ id: item.id }));
}

const TABS = ["requirements", "base", "matrix", "outputs", "log", "process"] as const;
type TabKey = (typeof TABS)[number];

async function CaseDetail({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ tab?: string }>;
}) {
  const { id } = await params;
  const { tab } = await searchParams;
  // 저장된 검토 건(DB 번호)은 로그인한 사람의 데이터를 읽는 화면이 맡는다.
  if (caseIdFromPath(`/reviews/${id}`)) return <LiveCase id={id} />;
  // 이 브라우저에서 새로 만든 검토 건(예시 흐름)은 저장된 값을 읽는 화면이 맡는다.
  if (id.startsWith(NEW_CASE_PREFIX)) return <NewCaseFlow id={id} />;
  const item = getCase(id);
  if (!item) notFound();

  // 예시 요구사항은 첫 검토 건에만 있다. 나머지는 틀만 보여 준다.
  if (id !== "rc-001") {
    return (
      <>
        <PageHeader title={item.title} description="이 예시 검토 건에는 상세 데이터가 없어요." />
        <p className="rounded-lg border border-dashed border-line bg-surface p-8 text-center text-muted">
          &quot;고객 A 신규 요구&quot; 검토 건을 열면 대조 결과와 확정 화면을 써 볼 수 있어요.
        </p>
      </>
    );
  }

  const initialTab: TabKey = TABS.find((key) => key === tab) ?? "matrix";
  return <CaseWorkspace item={item} initialRequirements={exampleRequirements} initialTab={initialTab} />;
}

// params·searchParams는 Suspense 안에서 읽는다(캐시 컴포넌트를 켜 둔 Next 규칙).
export default function CaseDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ tab?: string }>;
}) {
  return (
    <Suspense fallback={<p className="text-muted">불러오는 중…</p>}>
      <ResearcherOnly>
        <CaseDetail params={params} searchParams={searchParams} />
      </ResearcherOnly>
    </Suspense>
  );
}
