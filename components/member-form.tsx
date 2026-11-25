"use client";

import { useState, type FormEvent } from "react";
import type { Role } from "@/lib/types";
import { DialogButtons } from "./dialog-frame";

export interface NewMemberInput {
  email: string;
  displayName: string;
  role: Role;
  password: string;
}

const FIELD = "mt-1 h-10 w-full rounded-md border border-line bg-bg px-3 text-fg";

// 구성원 추가(회원 가입 없음, 관리자가 계정을 만든다). 첫 비밀번호는 관리자가 정해 본인에게 따로 알려 준다.
export function MemberForm({ onCancel, onSubmit, busy }: { onCancel: () => void; onSubmit: (input: NewMemberInput) => void; busy: boolean }) {
  const [input, setInput] = useState<NewMemberInput>({ email: "", displayName: "", role: "researcher", password: "" });
  const set = (patch: Partial<NewMemberInput>) => setInput((prev) => ({ ...prev, ...patch }));
  const ready = input.email.trim() && input.displayName.trim() && input.password.length >= 6;

  function submit(event: FormEvent) {
    event.preventDefault();
    if (ready && !busy) onSubmit(input);
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block text-xs text-muted">
        이메일
        <input type="email" name="email" autoComplete="off" spellCheck={false} required value={input.email}
          onChange={(e) => set({ email: e.target.value })} placeholder="name@company.com…" className={FIELD} />
      </label>
      <label className="block text-xs text-muted">
        이름 (확정 이력에 확정자로 남아요)
        <input name="display_name" autoComplete="off" required value={input.displayName}
          onChange={(e) => set({ displayName: e.target.value })} className={FIELD} />
      </label>
      <label className="block text-xs text-muted">
        역할
        <select value={input.role} onChange={(e) => set({ role: e.target.value as Role })} className={FIELD}>
          <option value="researcher">연구원</option>
          <option value="admin">관리자</option>
        </select>
      </label>
      <label className="block text-xs text-muted">
        첫 비밀번호 (6자 이상, 본인에게 따로 알려 주세요)
        <input type="text" name="new_password" autoComplete="new-password" spellCheck={false} required minLength={6}
          value={input.password} onChange={(e) => set({ password: e.target.value })} className={FIELD} />
      </label>
      <DialogButtons onCancel={onCancel} submitLabel={busy ? "만드는 중…" : "계정 만들기"} disabled={!ready || busy} />
    </form>
  );
}
