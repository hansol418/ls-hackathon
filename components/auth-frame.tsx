import type { ReactNode } from "react";
import { APP_NAME, APP_TAGLINE } from "@/lib/app-name";
import { LogoMark } from "./logo";
import { VERDICT_META } from "./verdict";
import type { Verdict } from "@/lib/types";

// 로그인·초대 화면의 공통 틀(IA AUTH-01, AUTH-02). 레퍼런스(SaaSFrame·Untitled UI·shadcn의 분할 로그인): 왼쪽 브랜드 면에
// 한 줄 가치와 제품 미리보기를, 오른쪽에 입력 두 칸짜리 폼을 둔다. 좁은 화면에서는 브랜드 면을 숨기고 폼만 보인다.
const PREVIEW_ROWS: Array<{ id: string; text: string; verdict: Verdict }> = [
  { id: "R-1", text: "절연저항 100 MΩ 이상", verdict: "satisfied" },
  { id: "R-3", text: "동작 온도 -40 ~ +85 ℃", verdict: "partial" },
  { id: "R-8", text: "염수 분무 96시간", verdict: "missing" },
];

const PRINCIPLES = ["판정은 규칙이, 설명은 AI가", "모든 판정에 요구·시험 원문 근거", "확정은 언제나 사람이"];

function BrandPanel() {
  return (
    <aside
      aria-hidden="true"
      className="relative hidden flex-col justify-between overflow-hidden bg-[#0a2a2e] p-10 text-white lg:flex"
      style={{
        backgroundImage:
          "radial-gradient(900px 500px at 15% -10%, rgba(45,212,191,.28), transparent 60%), radial-gradient(700px 420px at 110% 110%, rgba(13,133,133,.6), transparent 60%)",
      }}
    >
      <div
        className="pointer-events-none absolute inset-0 opacity-[.07]"
        style={{
          backgroundImage:
            "linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)",
          backgroundSize: "36px 36px",
        }}
      />

      <div className="relative flex items-center gap-3">
        <LogoMark size={36} tone="light" />
        <span className="text-lg font-semibold tracking-tight">{APP_NAME}</span>
      </div>

      <div className="relative max-w-md">
        <h2 className="text-[30px] font-semibold leading-tight tracking-tight">
          요구와 시험 사이,
          <br />
          빠진 곳을 이어서 봅니다.
        </h2>
        <p className="mt-3 text-[15px] leading-relaxed text-teal-50/80">
          고객 요구가 시험으로 모두 증명됐는지 조건 단위로 확인하고, 근거와 함께 확정까지 남깁니다.
        </p>

        <div className="mt-8 rounded-xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
          <p className="mb-2 text-xs text-teal-50/70">판정 미리보기 (예시)</p>
          <ul className="space-y-2">
            {PREVIEW_ROWS.map((row) => {
              const meta = VERDICT_META[row.verdict];
              return (
                <li key={row.id} className="flex items-center gap-3 rounded-lg bg-white px-3 py-2 text-[13px] text-slate-900">
                  <span className="num w-8 shrink-0 text-xs text-slate-500">{row.id}</span>
                  <span className="min-w-0 flex-1 truncate">{row.text}</span>
                  <span
                    className="inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium"
                    style={{ color: meta.fg, background: meta.bg }}
                  >
                    {meta.icon}
                    {meta.label}
                  </span>
                </li>
              );
            })}
          </ul>
        </div>
      </div>

      <ul className="relative flex flex-wrap gap-x-5 gap-y-1 text-xs text-teal-50/75">
        {PRINCIPLES.map((text) => (
          <li key={text} className="flex items-center gap-1.5">
            <span aria-hidden="true" className="text-teal-300">
              ✓
            </span>
            {text}
          </li>
        ))}
      </ul>
    </aside>
  );
}

export function AuthFrame({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  return (
    <main className="grid min-h-screen bg-bg text-fg lg:grid-cols-[1.1fr_1fr]">
      <BrandPanel />
      <div className="flex flex-col px-5 py-8 sm:px-10">
        <div className="flex flex-1 items-center justify-center">
          <div className="w-full max-w-[380px]">
            <div className="mb-8 flex items-center gap-2.5 lg:hidden">
              <LogoMark size={32} />
              <div className="leading-tight">
                <p className="font-semibold">{APP_NAME}</p>
                <p className="text-xs text-muted">{APP_TAGLINE}</p>
              </div>
            </div>
            <h1 className="text-[26px] font-semibold tracking-tight">{title}</h1>
            <p className="mt-1.5 text-sm text-muted">{description}</p>
            <div className="mt-7">{children}</div>
          </div>
        </div>
        <p className="mt-6 text-center text-xs text-muted">예시 화면입니다. 아직 서버와 연결되지 않았어요.</p>
      </div>
    </main>
  );
}
