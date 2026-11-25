import type { ReactNode } from "react";

// 로그인·초대 화면의 공통 틀. 가운데 작은 카드 하나만 두고 메뉴는 없다(IA AUTH-01, AUTH-02).
export function AuthFrame({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-bg px-4 py-10 text-fg">
      <div className="w-full max-w-[400px]">
        <p className="mb-6 text-center text-[15px] font-semibold text-accent">요구↔시험 대조</p>
        <section className="rounded-lg border border-line bg-surface p-6">
          <h1 className="text-lg font-semibold">{title}</h1>
          <p className="mt-1 text-sm text-muted">{description}</p>
          <div className="mt-5">{children}</div>
        </section>
        <p className="mt-4 text-center text-xs text-muted">예시 화면입니다. 아직 서버와 연결되지 않았어요.</p>
      </div>
    </main>
  );
}
