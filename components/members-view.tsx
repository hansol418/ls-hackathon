"use client";

import { useState, type FormEvent } from "react";
import { mockMembers, type Member } from "@/lib/mock-admin";
import type { Role } from "@/lib/types";
import { PageHeader } from "./card";
import { EmptyState } from "./empty-state";
import { DialogButtons, DialogFrame } from "./dialog-frame";
import { LockIcon, PlusIcon } from "./icons";
import { useRole } from "./role-context";

const ROLE_LABEL: Record<Role, string> = { researcher: "연구원", admin: "관리자" };
const STATUS_LABEL: Record<Member["status"], string> = {
  active: "사용 중",
  invited: "초대 대기",
  inactive: "비활성",
};

function InviteForm({ onCancel, onSubmit }: { onCancel: () => void; onSubmit: (email: string, role: Role) => void }) {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<Role>("researcher");

  function submit(event: FormEvent) {
    event.preventDefault();
    if (email.trim()) onSubmit(email.trim(), role);
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block text-xs text-muted">
        이메일
        <input
          type="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          className="mt-1 h-10 w-full rounded-md border border-line bg-bg px-3 text-fg"
        />
      </label>
      <label className="block text-xs text-muted">
        역할
        <select
          value={role}
          onChange={(event) => setRole(event.target.value as Role)}
          className="mt-1 h-10 w-full rounded-md border border-line bg-bg px-3 text-fg"
        >
          <option value="researcher">연구원</option>
          <option value="admin">관리자</option>
        </select>
      </label>
      <DialogButtons onCancel={onCancel} submitLabel="초대 보내기" disabled={!email.trim()} />
    </form>
  );
}

// ADM-01 구성원: 초대, 역할 변경, 비활성화. 삭제는 없다(확정 이력을 보존하려고 비활성화만 한다).
export function MembersView() {
  const role = useRole();
  const [members, setMembers] = useState<Member[]>(mockMembers);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [roleTarget, setRoleTarget] = useState<Member | undefined>();
  const [notice, setNotice] = useState("");

  if (role !== "admin") {
    return (
      <>
        <PageHeader title="구성원" />
        <EmptyState
          icon={<LockIcon />}
          title="관리자만 볼 수 있는 화면이에요"
          description="구성원 초대와 역할 변경은 관리자가 해요. 예시를 보려면 위쪽 '보기 역할'을 관리자로 바꿔 주세요."
        />
      </>
    );
  }

  function invite(email: string, nextRole: Role) {
    setMembers((prev) => [
      ...prev,
      { id: `m${prev.length + 1}`, name: "(초대 대기)", email, role: nextRole, status: "invited" },
    ]);
    setInviteOpen(false);
    setNotice(`${email}로 초대를 보냈어요(예시 화면이라 메일은 보내지 않아요).`);
  }

  function changeRole() {
    if (!roleTarget) return;
    const next: Role = roleTarget.role === "admin" ? "researcher" : "admin";
    setMembers((prev) => prev.map((m) => (m.id === roleTarget.id ? { ...m, role: next } : m)));
    setNotice(`${roleTarget.name}의 역할을 ${ROLE_LABEL[next]}로 바꿨어요.`);
    setRoleTarget(undefined);
  }

  function toggleActive(target: Member) {
    const next: Member["status"] = target.status === "inactive" ? "active" : "inactive";
    setMembers((prev) => prev.map((m) => (m.id === target.id ? { ...m, status: next } : m)));
    setNotice(`${target.name}을(를) ${next === "inactive" ? "비활성화" : "다시 사용"}했어요. 확정 이력은 그대로 남아요.`);
  }

  const nextRole = roleTarget?.role === "admin" ? "researcher" : "admin";

  return (
    <>
      <PageHeader
        title="구성원"
        eyebrow="관리"
        description="구성원 초대, 역할 변경, 비활성화는 관리자만 해요. 남의 검토 건과 문서는 볼 수 없어요."
        action={
          <button
            type="button"
            onClick={() => setInviteOpen(true)}
            className="inline-flex h-10 items-center gap-1.5 rounded-md bg-accent px-4 font-medium text-on-accent hover:opacity-90"
          >
            <PlusIcon width={16} height={16} />
            구성원 초대
          </button>
        }
      />

      <div aria-live="polite">
        {notice && <p className="mb-3 rounded-md bg-[var(--ok-bg)] px-3 py-2 text-[var(--ok-fg)]">{notice}</p>}
      </div>

      <div className="overflow-x-auto card">
        <table className="w-full min-w-[640px] border-collapse text-[13px]">
          <thead>
            <tr className="border-b border-line text-left text-xs text-muted">
              <th className="h-10 px-4 font-medium">이름</th>
              <th className="h-10 px-4 font-medium">이메일</th>
              <th className="h-10 px-4 font-medium">역할</th>
              <th className="h-10 px-4 font-medium">상태</th>
              <th className="h-10 px-4 text-right font-medium">작업</th>
            </tr>
          </thead>
          <tbody>
            {members.map((member) => (
              <tr key={member.id} className={`border-b border-line last:border-b-0 ${member.status === "inactive" ? "opacity-50" : ""}`}>
                <td className="h-10 px-4 font-medium">{member.name}</td>
                <td className="px-4 py-2 text-muted">{member.email}</td>
                <td className="px-4 py-2">{ROLE_LABEL[member.role]}</td>
                <td className="px-4 py-2">{STATUS_LABEL[member.status]}</td>
                <td className="px-4 py-2 text-right">
                  <button
                    type="button"
                    onClick={() => setRoleTarget(member)}
                    disabled={member.status !== "active"}
                    className="h-9 rounded-md px-2 text-accent hover:bg-accent-soft disabled:opacity-40"
                  >
                    역할 변경
                  </button>
                  <button
                    type="button"
                    onClick={() => toggleActive(member)}
                    disabled={member.status === "invited"}
                    className="h-9 rounded-md px-2 text-muted hover:bg-bg disabled:opacity-40"
                  >
                    {member.status === "inactive" ? "다시 사용" : "비활성화"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <DialogFrame open={inviteOpen} onClose={() => setInviteOpen(false)} title="구성원 초대">
        <InviteForm onCancel={() => setInviteOpen(false)} onSubmit={invite} />
      </DialogFrame>

      <DialogFrame open={!!roleTarget} onClose={() => setRoleTarget(undefined)} title="역할 변경 확인">
        {roleTarget && (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              changeRole();
            }}
            className="space-y-4"
          >
            <p className="text-sm">
              <strong>{roleTarget.name}</strong>의 역할을 {ROLE_LABEL[roleTarget.role]}에서{" "}
              <strong>{ROLE_LABEL[nextRole]}</strong>로 바꿔요.
            </p>
            <p className="rounded-md bg-bg p-3 text-sm text-muted">
              {nextRole === "admin"
                ? "관리자가 되면 구성원 초대, 역할 변경, 비활성화를 할 수 있어요. 남의 검토 건은 여전히 볼 수 없어요."
                : "연구원이 되면 구성원 관리 화면이 보이지 않아요. 지금까지의 확정 이력은 그대로 남아요."}
            </p>
            <DialogButtons onCancel={() => setRoleTarget(undefined)} submitLabel="역할 바꾸기" />
          </form>
        )}
      </DialogFrame>
    </>
  );
}
