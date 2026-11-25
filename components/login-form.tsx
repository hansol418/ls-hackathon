"use client";

import { useState, type FormEvent } from "react";

// AUTH-01: 이메일+비밀번호 기본 로그인. 소셜 로그인은 없다. 실패 이유는 구별해서 알린다(PRD F-01).
const ERROR_TEXT = {
  wrong: "이메일이나 비밀번호가 맞지 않아요. 다시 확인해 주세요.",
  inactive: "비활성화된 계정이에요. 관리자에게 문의해 주세요.",
  empty: "이메일과 비밀번호를 모두 입력해 주세요.",
} as const;

type ErrorKey = keyof typeof ERROR_TEXT;

export function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<ErrorKey | null>(null);
  const [preview, setPreview] = useState<"" | ErrorKey>("");

  function submit(event: FormEvent) {
    event.preventDefault();
    if (preview) {
      setError(preview);
      return;
    }
    setError(!email.trim() || !password ? "empty" : null);
  }

  const fieldClass = "mt-1 h-11 w-full rounded-md border border-line bg-bg px-3 text-fg";

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <label className="block text-xs text-muted">
        이메일
        <input
          type="email"
          autoComplete="username"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          className={fieldClass}
        />
      </label>
      <label className="block text-xs text-muted">
        비밀번호
        <input
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          className={fieldClass}
        />
      </label>
      {error && (
        <p role="alert" className="rounded-md bg-[var(--missing-bg)] p-3 text-[13px] text-[var(--missing-fg)]">
          <span aria-hidden="true">✕ </span>
          {ERROR_TEXT[error]}
        </p>
      )}
      <button
        type="submit"
        className="h-11 w-full rounded-md bg-accent text-[14px] font-medium text-on-accent hover:opacity-90"
      >
        로그인
      </button>
      <p className="text-xs text-muted">
        초대를 받은 분만 쓸 수 있어요. 비밀번호를 잊었다면 관리자에게 다시 초대해 달라고 해 주세요.
      </p>
      <label className="block border-t border-line pt-3 text-xs text-muted">
        오류 모양 미리 보기(예시 화면 전용)
        <select
          value={preview}
          onChange={(event) => setPreview(event.target.value as "" | ErrorKey)}
          className="mt-1 h-10 w-full rounded-md border border-line bg-bg px-2 text-fg"
        >
          <option value="">보지 않음</option>
          <option value="wrong">비밀번호가 틀렸을 때</option>
          <option value="inactive">비활성화된 계정</option>
        </select>
      </label>
    </form>
  );
}
