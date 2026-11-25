"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { EmptyState } from "./empty-state";
import { useRole } from "./role-context";

// 검토 건·확정 이력은 연구원 전용이다(IA: 관리자는 남의 검토 건을 보지 않는다). 메뉴에서 숨기는 것에 더해
// 주소로 들어와도 막는다. 예시 화면의 안내이고, 실제 서비스에서는 서버(DB 권한)에서도 막아야 한다.
export function ResearcherOnly({ children }: { children: ReactNode }) {
  const role = useRole();
  if (role !== "admin") return <>{children}</>;
  return (
    <EmptyState
      title="연구원만 볼 수 있어요"
      description="관리자는 다른 사람의 검토 건과 확정 이력을 볼 수 없어요. 홈에서 전체 진행 현황을 확인해 주세요."
      action={
        <Link href="/" className="inline-flex h-10 items-center rounded-xl bg-accent px-4 text-[13px] font-semibold text-on-accent">
          홈으로
        </Link>
      }
    />
  );
}
