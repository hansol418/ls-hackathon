"use client";

import { getMembers } from "@/lib/store/supabase-admin";
import type { MemberRow } from "@/lib/store/admin-overview";
import type { Role } from "@/lib/types";
import { PageHeader } from "./card";
import { EmptyState } from "./empty-state";
import { LockIcon } from "./icons";
import { useRole } from "./role-context";
import { useLoaded } from "./use-loaded";

const ROLE_LABEL: Record<Role, string> = { researcher: "연구원", admin: "관리자" };
const STATUS_LABEL: Record<MemberRow["status"], string> = { active: "사용 중", inactive: "비활성" };

// ADM-01 구성원: 실제 계정을 읽기만 한다(RLS상 관리자만 모든 계정을 읽는다). 초대·역할 변경·비활성화는 서버 기능이 필요해서
// 시연판에서는 지원하지 않는다. 이메일은 로그인 정보라 이 화면에서 읽지 못한다.
export function MembersView() {
  const role = useRole();
  const { data, error } = useLoaded(getMembers);

  if (role !== "admin") {
    return (
      <>
        <PageHeader title="구성원" />
        <EmptyState
          icon={<LockIcon />}
          title="관리자만 볼 수 있는 화면이에요"
          description="구성원 목록은 관리자만 볼 수 있어요. 관리자 계정으로 로그인해 주세요."
        />
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="구성원"
        eyebrow="관리"
        description="실제 계정 목록이에요. 남의 검토 건과 문서는 볼 수 없어요."
      />
      <p className="mb-3 rounded-md bg-accent-soft px-3 py-2 text-[13px] text-accent">
        구성원 초대, 역할 변경, 비활성화는 시연판에서 지원하지 않아요(관리자 서버 기능이 필요해요). 계정은 관리자가 미리 만들어 둔 것만 로그인할 수 있어요.
      </p>
      {error && (
        <p role="alert" className="mb-3 rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[13px] text-[var(--missing-fg)]">{error}</p>
      )}
      <div className="overflow-x-auto card">
        <table className="w-full min-w-[480px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 px-4 font-medium">이름</th>
              <th className="h-10 px-4 font-medium">역할</th>
              <th className="h-10 px-4 font-medium">상태</th>
            </tr>
          </thead>
          <tbody>
            {data === null && !error && (
              <tr>
                <td colSpan={3} className="h-24 text-center text-muted">구성원을 불러오는 중…</td>
              </tr>
            )}
            {data?.length === 0 && (
              <tr>
                <td colSpan={3} className="h-24 text-center text-muted">구성원이 아직 없어요.</td>
              </tr>
            )}
            {(data ?? []).map((member) => (
              <tr key={member.id} className={`border-b border-line last:border-b-0 ${member.status === "inactive" ? "opacity-50" : ""}`}>
                <td className="h-10 px-4 font-medium">{member.name}</td>
                <td className="px-4 py-2">{ROLE_LABEL[member.role]}</td>
                <td className="px-4 py-2">{STATUS_LABEL[member.status]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
