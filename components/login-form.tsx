"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { loginEmail } from "@/lib/login-id";
import { browserSupabase } from "@/lib/supabase-browser";

// AUTH-01: 아이디+비밀번호 로그인(2026-11-26 한솔 결정: 회원 가입 없이 관리자가 정한 계정만). 아이디는 내부 주소로 바꿔 Supabase에 넘긴다(lib/login-id). 소셜 로그인은 없다. 실패 이유는 구별해서 알린다(PRD F-01).
// 레퍼런스(LogRocket·UXPin·Descope): 입력은 두 칸, 비밀번호 보이기 버튼, 어느 칸이 문제인지와 다음 행동을 알리는 오류 문구.
const ERROR_TEXT = {
  wrong: "아이디나 비밀번호가 맞지 않아요. 다시 확인해 주세요.",
  inactive: "비활성화된 계정이에요. 관리자에게 문의해 주세요.",
  empty: "아이디와 비밀번호를 모두 입력해 주세요.",
  settings: "로그인 설정이 없어요(NEXT_PUBLIC_SUPABASE_URL·PUBLISHABLE_KEY). 관리자에게 알려 주세요.",
  network: "로그인 서버에 연결하지 못했어요. 인터넷 연결을 확인하고 다시 시도해 주세요.",
} as const;

type ErrorKey = keyof typeof ERROR_TEXT;

export function LoginForm() {
  const [userId, setUserId] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
  const [error, setError] = useState<ErrorKey | null>(null);
  const [idProblem, setIdProblem] = useState("");
  const [pending, setPending] = useState(false);
  const router = useRouter();

  async function submit(event: FormEvent) {
    event.preventDefault();
    setIdProblem("");
    if (!userId.trim() || !password) return setError("empty");
    const account = loginEmail(userId);
    if (!account.ok) {
      setError(null);
      return setIdProblem(account.message);
    }
    const supabase = browserSupabase();
    if (!supabase) return setError("settings");
    setPending(true);
    setError(null);
    const result = await signIn(supabase, account.email, password);
    setPending(false);
    if (result) return setError(result);
    router.replace("/");
  }

  const fieldClass =
    "mt-1.5 h-11 w-full rounded-lg border border-line bg-surface px-3.5 text-[14px] text-fg outline-none transition-colors placeholder:text-muted/60 focus:border-accent focus:ring-2 focus:ring-accent/25";

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <label className="block text-[13px] font-medium">
        아이디
        <input
          type="text"
          name="username"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          placeholder="예: ieum-demo"
          value={userId}
          onChange={(event) => setUserId(event.target.value)}
          aria-invalid={idProblem ? true : undefined}
          aria-describedby={idProblem ? "login-id-problem" : undefined}
          className={fieldClass}
        />
        {idProblem && <span id="login-id-problem" role="alert" className="mt-1 block text-xs font-normal text-[var(--missing-fg)]">{idProblem}</span>}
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
        disabled={pending}
        className="h-11 w-full rounded-lg bg-accent text-[14px] font-semibold text-on-accent transition-opacity hover:opacity-90 disabled:opacity-60"
      >
        {pending ? "로그인하는 중…" : "로그인"}
      </button>
      <p className="rounded-lg bg-accent-soft p-3 text-xs leading-relaxed text-muted">
        회원 가입은 없어요. 관리자가 만들어 준 계정으로만 쓸 수 있고, 비밀번호를 잊었다면 관리자에게 다시 정해 달라고 해 주세요.
      </p>
    </form>
  );
}

type Client = NonNullable<ReturnType<typeof browserSupabase>>;

// 실패 이유를 구별한다(PRD F-01): 틀린 비밀번호, 비활성 계정(로그인 뒤 profiles.is_active로 확인), 연결 실패.
async function signIn(supabase: Client, email: string, password: string): Promise<ErrorKey | null> {
  try {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error || !data.user) return error?.status && error.status >= 500 ? "network" : "wrong";
    const { data: profile } = await supabase.from("profiles").select("is_active").eq("id", data.user.id).maybeSingle();
    if (profile && profile.is_active === false) {
      await supabase.auth.signOut();
      return "inactive";
    }
    return null;
  } catch {
    return "network";
  }
}
