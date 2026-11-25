"use client";

import { useRef, useState, useTransition } from "react";
import { askChatbot } from "@/lib/chatbot/chat-client";
import { addTurns, type ChatTurn } from "@/lib/chatbot/chat-rules";
import { currentAccessToken } from "@/lib/supabase-browser";
import type { Entry } from "./chat-exchange";

const MOVED = "다른 화면으로 옮겼어요. 앞 대화는 이어 가지 않고, 지금 화면의 검토 건으로 새로 답해요.";

// 대화 상태(화면에 쌓인 질문·답, 서버에 보낼 앞선 대화, 기다리는 중). 브라우저 저장소에는 쓰지 않는다.
export function useChatSession(caseId: string | null) {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [history, setHistory] = useState<ChatTurn[]>([]);
  const [historyCase, setHistoryCase] = useState(caseId);
  const [pending, startTransition] = useTransition();
  const nextId = useRef(1);

  // 다른 검토 건으로 옮기면 앞 대화는 서버에 보내지 않는다(다른 건의 맥락이 섞이지 않게). 화면의 대화는 남기고 알린다.
  if (caseId !== historyCase) {
    setHistoryCase(caseId);
    if (history.length > 0) {
      setHistory([]);
      setEntries((list) => [...list, { kind: "note", id: nextId.current++, text: MOVED }]);
    }
  }

  function send(question: string, targetCase: string) {
    const id = nextId.current++;
    setEntries((list) => [...list, { kind: "exchange", id, question }]);
    startTransition(async () => {
      const token = await currentAccessToken();
      const result = token.ok
        ? await askChatbot({ caseId: targetCase, question, history, token: token.token })
        : { ok: false as const, message: token.message };
      setEntries((list) => list.map((e) => (e.id !== id || e.kind !== "exchange" ? e
        : result.ok ? { ...e, reply: result.reply } : { ...e, error: result.message })));
      if (result.ok) setHistory((turns) => addTurns(turns, question, result.reply.answer));
    });
  }

  return { entries, pending, send };
}
