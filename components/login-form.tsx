"use client";

import { useState, type FormEvent } from "react";

// AUTH-01: 이메일+비밀번호 기본 로그인. 소셜 로그인은 없다. 실패 이유는 구별해서 알린다(PRD F-01).
// 레퍼런스(LogRocket·UXPin·Descope): 입력은 두 칸, 비밀번호 보이기 버튼, 어느 칸이 문제인지와 다음 행동을 알리는 오류 문구.
const ERROR_TEXT = {
  wrong: "이메일이나 비밀번호가 맞지 않아요. 다시 확인해 주세요.",
  inactive: "비활성화된 계정이에요. 관리자에게 문의해 주세요.",
  empty: "이메일과 비밀번호를 모두 입력해 주세요.",
} as const;

type ErrorKey = keyof typeof ERROR_TEXT;

export function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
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

  const fieldClass =
    "mt-1.5 h-11 w-full rounded-lg border border-line bg-surface px-3.5 text-[14px] text-fg outline-none transition-colors placeholder:text-muted/60 focus:border-accent focus:ring-2 focus:ring-accent/25";

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <label className="block text-[13px] font-medium">
        이메일
        <input
          type="email"
          autoComplete="username"
          placeholder="name@company.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          className={fieldClass}
        />
      </label>
      <label className="block text-[13px] font-medium">
        비밀번호
        <span className="relative block">
          <input
            type={visible ? "text" : "password"}
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className={`${fieldClass} pr-16`}
          />
          <button
            type="button"
            onClick={() => setVisible((prev) => !prev)}
            aria-pressed={visible}
            aria-label={visible ? "비밀번호 가리기" : "비밀번호 보기"}
            className="absolute inset-y-0 right-1.5 mt-1.5 h-11 rounded-md px-2.5 text-xs font-normal text-muted hover:text-fg"
          >
            {visible ? "가리기" : "보기"}
          </button>
        </span>
      </label>
      {error && (
        <p role="alert" className="rounded-lg bg-[var(--missing-bg)] p-3 text-[13px] text-[var(--missing-fg)]">
          <span aria-hidden="true">✕ </span>
          {ERROR_TEXT[error]}
        </p>
      )}
      <button
        type="submit"
        className="h-11 w-full rounded-lg bg-accent text-[14px] font-semibold text-on-accent transition-opacity hover:opacity-90"
      >
        로그인
      </button>
      <p className="rounded-lg bg-accent-soft p-3 text-xs leading-relaxed text-muted">
        초대를 받은 분만 쓸 수 있어요. 비밀번호를 잊었다면 관리자에게 다시 초대해 달라고 해 주세요.
      </p>
      <details className="border-t border-line pt-3 text-xs text-muted">
        <summary className="cursor-pointer select-none">예시 화면 전용: 오류 모양 미리 보기</summary>
        <select
          value={preview}
          onChange={(event) => setPreview(event.target.value as "" | ErrorKey)}
          aria-label="오류 모양 미리 보기"
          className="mt-2 h-10 w-full rounded-md border border-line bg-surface px-2 text-fg"
        >
          <option value="">보지 않음</option>
          <option value="wrong">비밀번호가 틀렸을 때</option>
          <option value="inactive">비활성화된 계정</option>
        </select>
      </details>
    </form>
  );
}
