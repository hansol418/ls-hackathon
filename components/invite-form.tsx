"use client";

import { useState, type FormEvent } from "react";

// AUTH-02: 초대 메일의 링크로 들어와 비밀번호를 정한다. 초대받지 않은 사람은 가입할 수 없다.
const MIN_LENGTH = 8;

export function InviteForm({ email }: { email: string }) {
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    if (password.length < MIN_LENGTH) {
      setMessage(`비밀번호는 ${MIN_LENGTH}자 이상으로 정해 주세요.`);
    } else if (password !== confirm) {
      setMessage("두 비밀번호가 달라요. 같은 비밀번호를 한 번 더 입력해 주세요.");
    } else {
      setMessage("");
    }
  }

  const fieldClass =
    "mt-1.5 h-11 w-full rounded-lg border border-line bg-surface px-3.5 text-[14px] text-fg outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/25";

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <p className="rounded-md bg-bg p-3 text-[13px]">
        초대받은 이메일: <span className="num font-medium">{email}</span>
      </p>
      <label className="block text-xs text-muted">
        새 비밀번호 ({MIN_LENGTH}자 이상)
        <input
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          className={fieldClass}
        />
      </label>
      <label className="block text-xs text-muted">
        비밀번호 한 번 더
        <input
          type="password"
          autoComplete="new-password"
          value={confirm}
          onChange={(event) => setConfirm(event.target.value)}
          className={fieldClass}
        />
      </label>
      {message && (
        <p role="alert" className="rounded-md bg-[var(--missing-bg)] p-3 text-[13px] text-[var(--missing-fg)]">
          <span aria-hidden="true">✕ </span>
          {message}
        </p>
      )}
      <button
        type="submit"
        className="h-11 w-full rounded-lg bg-accent text-[14px] font-semibold text-on-accent hover:opacity-90"
      >
        비밀번호 정하고 시작하기
      </button>
    </form>
  );
}
