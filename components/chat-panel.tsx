"use client";

import { useState, type FormEvent } from "react";

interface Message {
  from: "user" | "bot";
  text: string;
  cite?: string;
}

// CHAT-01 챗봇 자리. 실제 답은 만들지 않고, 말투와 모양(근거를 함께 인용, 판정은 못 바꿈)만 보여 준다.
function exampleAnswer(question: string): Message {
  if (/온도|-40|85/.test(question)) {
    return {
      from: "bot",
      text: "R-3은 고온(+85 ℃) 시험만 있고 저온(-40 ℃) 쪽 시험은 찾지 못했어요(예시 답변).",
      cite: "기존 시험 결과 시트 DVP&R 행 7",
    };
  }
  return {
    from: "bot",
    text: "이 화면은 챗봇 자리예요. 실제 답은 근거 문장을 함께 인용해서 낼 예정이에요(예시 답변).",
  };
}

export function ChatPanel() {
  const [messages, setMessages] = useState<Message[]>([
    { from: "bot", text: "내 검토 건의 문서와 확정 이력에 대해 물어보세요. 판정을 바꾸지는 못해요." },
  ]);
  const [draft, setDraft] = useState("");

  function send(event: FormEvent) {
    event.preventDefault();
    const text = draft.trim();
    if (!text) return;
    setMessages((prev) => [...prev, { from: "user", text }, exampleAnswer(text)]);
    setDraft("");
  }

  return (
    <div className="flex h-full min-h-72 flex-col gap-3">
      <ul className="flex-1 space-y-2 overflow-y-auto" aria-live="polite" aria-label="대화">
        {messages.map((message, index) => (
          <li
            key={index}
            className={`max-w-[90%] rounded-lg px-3 py-2 ${
              message.from === "user" ? "ml-auto bg-accent text-on-accent" : "bg-bg"
            }`}
          >
            {message.text}
            {message.cite && <span className="mt-1 block text-[11px] opacity-70">근거: {message.cite}</span>}
          </li>
        ))}
      </ul>
      <form onSubmit={send} className="flex gap-2">
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="예: R-3은 왜 부분 검증이에요?"
          aria-label="챗봇에 물어보기"
          className="h-10 min-w-0 flex-1 rounded-md border border-line bg-surface px-3"
        />
        <button type="submit" className="h-10 rounded-md bg-accent px-4 font-medium text-on-accent hover:opacity-90">
          보내기
        </button>
      </form>
      <p className="text-[11px] text-muted">예시 화면이라 실제 답은 만들지 않아요.</p>
    </div>
  );
}
