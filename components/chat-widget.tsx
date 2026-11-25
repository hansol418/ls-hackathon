"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { APP_NAME } from "@/lib/app-name";
import { ChatIcon, CloseIcon, DocIcon, MinusIcon } from "./icons";
import { LogoMark } from "./logo";

// CHAT-01 챗봇: 화면 오른쪽 아래의 둥근 버튼을 누르면 작은 대화 창이 뜬다(레퍼런스: 채팅 위젯 지침, SaaSFrame·Adobe XD·Baymard).
// - 대화 창은 화면을 덮지 않는다(비모달). 열어 둔 채로 표를 계속 볼 수 있고, Esc로 닫는다.
// - 근거 문장을 칩으로 함께 보인다(Telerik 인용 칩 방식). 판정은 바꾸지 못한다는 점을 창 안에 적어 둔다.
// 실제 답은 만들지 않고 말투와 모양만 보여 주는 예시다.
interface Message {
  from: "user" | "bot";
  text: string;
  cite?: string;
}

const SUGGESTIONS = ["R-3은 왜 부분 검증이에요?", "확정 대기 중인 요구가 뭐예요?", "규격판이 다르면 어떻게 돼요?"];

function exampleAnswer(question: string): Message {
  if (/온도|-40|85|R-3/.test(question)) {
    return {
      from: "bot",
      text: "R-3은 고온(+85 ℃) 시험만 있고 저온(-40 ℃) 쪽 시험은 찾지 못했어요(예시 답변).",
      cite: "기존 시험 결과 시트 DVP&R 행 7",
    };
  }
  if (/규격판|판이|2010|2023/.test(question)) {
    return {
      from: "bot",
      text: "요구가 정한 규격판과 시험의 판이 다르면 값이 같아도 확인 필요(규격판 다름)예요. 연구원이 변경점을 보고 정해요(예시 답변).",
      cite: "라벨링 지침서 S7",
    };
  }
  return {
    from: "bot",
    text: "이 창은 챗봇 자리예요. 실제 답은 근거 문장을 함께 인용해서 낼 예정이에요(예시 답변).",
  };
}

export function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { from: "bot", text: "내 검토 건의 문서와 확정 이력에 대해 물어보세요. 판정을 바꾸지는 못해요." },
  ]);
  const [draft, setDraft] = useState("");
  const listRef = useRef<HTMLUListElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const wasOpen = useRef(false);

  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
    function onKey(event: KeyboardEvent) {
      // 한글 조합 중 Esc나 다른 창이 이미 처리한 Esc에는 닫지 않는다.
      if (event.key === "Escape" && !event.isComposing && !event.defaultPrevented) setOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  // 창이 닫히면 포커스를 버튼으로 돌려준다(키보드 사용자가 길을 잃지 않게).
  useEffect(() => {
    if (!open && wasOpen.current) triggerRef.current?.focus();
    wasOpen.current = open;
  }, [open]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight });
  }, [messages]);

  function ask(text: string) {
    const trimmed = text.trim();
    if (!trimmed) return;
    setMessages((prev) => [...prev, { from: "user", text: trimmed }, exampleAnswer(trimmed)]);
    setDraft("");
  }

  function send(event: FormEvent) {
    event.preventDefault();
    ask(draft);
  }

  const SIZE = "h-[min(34rem,calc(100vh-8rem))] w-[min(24rem,calc(100vw-2rem))]";
  return (
    // 버튼 한 개가 오른쪽 아래 모서리를 기준으로 사각형 그대로 커져서 대화 창이 된다(버튼이 따로 남지 않는다). 닫으면 같은 자리의 버튼으로 오므라든다.
    <div
      className={`fixed bottom-[calc(4.5rem+env(safe-area-inset-bottom))] right-4 z-40 overflow-hidden rounded-2xl shadow-2xl transition-[width,height,background-color] duration-[380ms] ease-[cubic-bezier(0.22,0.9,0.28,1)] motion-reduce:transition-none md:bottom-6 md:right-6 ${
        open
          ? `${SIZE} border border-line bg-surface text-fg`
          : "h-14 w-14 rounded-2xl bg-accent text-on-accent hover:scale-105"
      }`}
    >
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setOpen(true)}
        aria-expanded={open}
        aria-label="챗봇 열기"
        tabIndex={open ? -1 : 0}
        className={`absolute inset-0 z-10 flex items-center justify-center transition-opacity duration-200 focus-visible:outline-offset-[-4px] ${
          open ? "pointer-events-none opacity-0" : "opacity-100 delay-100"
        }`}
      >
        <ChatIcon width={26} height={26} />
      </button>

      <section
        role="dialog"
        aria-label={`${APP_NAME} 챗봇`}
        aria-hidden={!open}
        inert={!open}
        className={`absolute bottom-0 right-0 flex flex-col transition-opacity ${SIZE} ${
          open ? "opacity-100 delay-150 duration-200" : "pointer-events-none opacity-0 duration-100"
        }`}
      >
      <header className="flex items-center gap-2.5 bg-accent px-4 py-3 text-on-accent">
        <LogoMark size={28} tone="light" />
        <div className="min-w-0 flex-1 leading-tight">
          <p className="text-[14px] font-semibold">{APP_NAME} 도우미</p>
          <p className="truncate text-[11px] text-on-accent/80">근거 문장과 함께 답해요 · 판정은 바꾸지 못해요</p>
        </div>
        <button
          type="button"
          onClick={() => setOpen(false)}
          aria-label="챗봇 작게 하기"
          className="flex h-8 w-8 items-center justify-center rounded-lg text-on-accent hover:bg-white/15"
        >
          <MinusIcon width={18} height={18} />
        </button>
        <button
          type="button"
          onClick={() => {
            setOpen(false);
            setMessages(messages.slice(0, 1));
          }}
          aria-label="챗봇 닫고 대화 지우기"
          className="flex h-8 w-8 items-center justify-center rounded-lg text-on-accent hover:bg-white/15"
        >
          <CloseIcon width={18} height={18} />
        </button>
      </header>

      <ul ref={listRef} className="flex-1 space-y-2.5 overflow-y-auto bg-bg p-4" aria-live="polite" aria-label="대화">
        {messages.map((message, index) => (
          <li key={index} className={message.from === "user" ? "flex justify-end" : "flex"}>
            <div
              className={`max-w-[88%] rounded-2xl px-3.5 py-2 text-[13px] leading-relaxed ${
                message.from === "user"
                  ? "rounded-br-md bg-accent text-on-accent"
                  : "rounded-bl-md border border-line bg-surface"
              }`}
            >
              {message.text}
              {message.cite && (
                <span className="mt-1.5 inline-flex items-center gap-1 rounded-md bg-accent-soft px-2 py-0.5 text-[11px] text-accent">
                  <DocIcon width={12} height={12} />
                  {message.cite}
                </span>
              )}
            </div>
          </li>
        ))}
      </ul>

      {messages.length <= 1 && (
        <div className="flex flex-wrap gap-1.5 border-t border-line bg-surface px-3 pt-3">
          {SUGGESTIONS.map((text) => (
            <button
              key={text}
              type="button"
              onClick={() => ask(text)}
              className="rounded-full border border-line px-3 py-1 text-xs text-muted hover:border-accent hover:text-accent"
            >
              {text}
            </button>
          ))}
        </div>
      )}

      <form onSubmit={send} className="flex gap-2 bg-surface p-3">
        <input
          ref={inputRef}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="궁금한 것을 물어보세요"
          aria-label="챗봇에 물어보기"
          className="h-10 min-w-0 flex-1 rounded-xl border border-line bg-bg px-3 text-[13px] outline-none focus:border-accent focus:ring-2 focus:ring-accent/25"
        />
        <button type="submit" className="h-10 rounded-xl bg-accent px-4 text-[13px] font-medium text-on-accent hover:opacity-90">
          보내기
        </button>
      </form>
      <p className="bg-surface px-4 pb-2.5 text-[11px] text-muted">예시 화면이라 실제 답은 만들지 않아요.</p>
      </section>
    </div>
  );
}
