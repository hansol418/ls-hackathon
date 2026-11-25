"use client";

import { useCallback, useEffect, useState } from "react";
import type { Member } from "@/lib/mock-admin";
import { createMember, listMembers, updateMember } from "@/lib/store/members-api";
import type { Role } from "@/lib/types";
import { PageHeader } from "./card";
import { EmptyState } from "./empty-state";
import { DialogButtons, DialogFrame } from "./dialog-frame";
import { LockIcon, PlusIcon } from "./icons";
import { useMe } from "./me-context";
import { MemberForm, type NewMemberInput } from "./member-form";

const ROLE_LABEL: Record<Role, string> = { researcher: "연구원", admin: "관리자" };
const STATUS_LABEL: Record<Member["status"], string> = { active: "사용 중", invited: "초대 대기", inactive: "비활성" };

// ADM-01 구성원: 계정 만들기(회원 가입 없음), 역할 변경, 비활성화(로그인 막음). 삭제는 없다(확정 이력 보존).
export function MembersView() {
  const me = useMe();
  if (me.role !== "admin") {
    return (
      <>
        <PageHeader title="구성원" />
        <EmptyState icon={<LockIcon />} title="관리자만 볼 수 있는 화면이에요" description="구성원 추가와 역할 변경은 관리자가 해요." />
      </>
    );
  }
  return <MembersAdmin myId={me.id} />;
}

function MembersAdmin({ myId }: { myId: string }) {
  const [members, setMembers] = useState<Member[] | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [roleTarget, setRoleTarget] = useState<Member | undefined>();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [failure, setFailure] = useState("");

  const reload = useCallback(() => {
    listMembers().then(setMembers, (reason: unknown) => setFailure(reason instanceof Error ? reason.message : String(reason)));
  }, []);
  useEffect(() => {
    reload();
  }, [reload]);

  // 서버에 저장한 뒤 목록을 다시 읽는다. 실패하면 이유를 보이고 목록은 그대로 둔다.
  async function run(work: () => Promise<void>, message: string): Promise<boolean> {
    setBusy(true);
    setFailure("");
    try {
      await work();
      setNotice(message);
      reload();
      return true;
    } catch (reason) {
      setNotice("");
      setFailure(reason instanceof Error ? reason.message : String(reason));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function create(input: NewMemberInput) {
    if (await run(() => createMember(input), `${input.email} 계정을 만들었어요. 첫 비밀번호를 본인에게 따로 알려 주세요.`)) setCreateOpen(false);
  }

  async function changeRole() {
    if (!roleTarget) return;
    const next: Role = roleTarget.role === "admin" ? "researcher" : "admin";
    if (await run(() => updateMember(roleTarget.id, { role: next }), `${roleTarget.name}의 역할을 ${ROLE_LABEL[next]}로 바꿨어요.`)) {
      setRoleTarget(undefined);
    }
  }

  function toggleActive(target: Member) {
    const activate = target.status === "inactive";
    const message = `${target.name}을(를) ${activate ? "다시 사용하게" : "비활성화(로그인 막음)"} 했어요. 확정 이력은 그대로 남아요.`;
    void run(() => updateMember(target.id, { isActive: activate }), message);
  }

  return (
    <>
      <PageHeader title="구성원" eyebrow="관리" description="회원 가입은 없어요. 관리자가 계정을 만들고, 역할을 바꾸고, 비활성화해요. 남의 검토 건과 문서는 볼 수 없어요."
        action={
          <button type="button" onClick={() => setCreateOpen(true)}
            className="inline-flex h-10 items-center gap-1.5 rounded-md bg-accent px-4 font-medium text-on-accent hover:opacity-90">
            <PlusIcon width={16} height={16} />
            구성원 추가
          </button>
        }
      />
      <div aria-live="polite">
        {notice && <p className="mb-3 rounded-md bg-[var(--ok-bg)] px-3 py-2 text-[var(--ok-fg)]">{notice}</p>}
        {failure && <p role="alert" className="mb-3 rounded-md bg-[var(--missing-bg)] px-3 py-2 text-[var(--missing-fg)]">{failure}</p>}
      </div>
      <MembersTable members={members} myId={myId} busy={busy} onRole={setRoleTarget} onToggle={toggleActive} />
      <DialogFrame open={createOpen} onClose={() => setCreateOpen(false)} title="구성원 추가">
        <MemberForm onCancel={() => setCreateOpen(false)} onSubmit={(input) => void create(input)} busy={busy} />
      </DialogFrame>
      <RoleDialog target={roleTarget} onCancel={() => setRoleTarget(undefined)} onConfirm={() => void changeRole()} />
    </>
  );
}

function MembersTable({ members, myId, busy, onRole, onToggle }: {
  members: Member[] | null; myId: string; busy: boolean; onRole: (m: Member) => void; onToggle: (m: Member) => void;
}) {
  return (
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
          {members === null && (
            <tr><td colSpan={5} className="h-24 text-center text-muted">구성원을 불러오는 중…</td></tr>
          )}
          {members?.map((member) => {
            const self = member.id === myId; // 자기 역할·사용 여부는 바꾸지 못한다(마지막 관리자가 잠기지 않게)
            return (
              <tr key={member.id} className={`border-b border-line last:border-b-0 ${member.status === "inactive" ? "opacity-50" : ""}`}>
                <td className="h-10 px-4 font-medium">{member.name}{self && <span className="ml-1 text-xs text-muted">(나)</span>}</td>
                <td className="px-4 py-2 text-muted">{member.email}</td>
                <td className="px-4 py-2">{ROLE_LABEL[member.role]}</td>
                <td className="px-4 py-2">{STATUS_LABEL[member.status]}</td>
                <td className="px-4 py-2 text-right">
                  <button type="button" onClick={() => onRole(member)} disabled={self || busy || member.status !== "active"}
                    className="h-9 rounded-md px-2 text-accent hover:bg-accent-soft disabled:opacity-40">역할 변경</button>
                  <button type="button" onClick={() => onToggle(member)} disabled={self || busy}
                    className="h-9 rounded-md px-2 text-muted hover:bg-bg disabled:opacity-40">
                    {member.status === "inactive" ? "다시 사용" : "비활성화"}
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function RoleDialog({ target, onCancel, onConfirm }: { target?: Member; onCancel: () => void; onConfirm: () => void }) {
  const next: Role = target?.role === "admin" ? "researcher" : "admin";
  return (
    <DialogFrame open={!!target} onClose={onCancel} title="역할 변경 확인">
      {target && (
        <form onSubmit={(event) => { event.preventDefault(); onConfirm(); }} className="space-y-4">
          <p className="text-sm">
            <strong>{target.name}</strong>의 역할을 {ROLE_LABEL[target.role]}에서 <strong>{ROLE_LABEL[next]}</strong>로 바꿔요.
          </p>
          <p className="rounded-md bg-bg p-3 text-sm text-muted">
            {next === "admin"
              ? "관리자가 되면 구성원 추가, 역할 변경, 비활성화를 할 수 있어요. 남의 검토 건은 여전히 볼 수 없어요."
              : "연구원이 되면 구성원 관리 화면이 보이지 않아요. 지금까지의 확정 이력은 그대로 남아요."}
          </p>
          <DialogButtons onCancel={onCancel} submitLabel="역할 바꾸기" />
        </form>
      )}
    </DialogFrame>
  );
}
