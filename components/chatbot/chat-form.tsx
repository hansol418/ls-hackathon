"use client";

import { useState, type FormEvent, type KeyboardEvent, type RefObject } from "react";
import { checkQuestion, MAX_QUESTION } from "@/lib/chatbot/chat-rules";

const EXAMPLES = ["부분 검증은 왜 나왔어?", "누락된 요구 알려 줘", "ISO 16750-4 저온 보관 기준은?", "지난번 비슷한 건은 어떻게 확정했어?"];
const NOT_A_CASE = "검토 건 상세 화면에서 열면 그 검토 건의 문서·판정으로 답해요. 검토 건을 먼저 열어 주세요.";

// 추천 질문과 입력창. 입력 중인 글은 이 컴포넌트에 있고, 창을 닫아도 컴포넌트가 살아 있어 남는다.
export function ChatForm({ caseId, pending, inputRef, onSend }: {
  caseId: string | null;
  pending: boolean;
  inputRef: RefObject<HTMLInputElement | null>;
  onSend: (question: string, caseId: string) => void;
}) {
  const [input, setInput] = useState("");
  const [problem, setProblem] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    if (pending) return;
    const checked = checkQuestion(input);
    if (!checked.ok) return setProblem(checked.message);
    if (!caseId) return setProblem(NOT_A_CASE);
    setProblem("");
    setInput("");
    onSend(checked.question, caseId);
  }

  // 한글 조합 중 Enter(글자 확정)는 보내기가 아니다
  function keepIme(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Enter" && (event.nativeEvent.isComposing || event.keyCode === 229)) event.preventDefault();
  }

  return (
    <>
      <div className="chatbot-suggest" role="group" aria-label="추천 질문">
        {EXAMPLES.map((text) => (
          <button key={text} type="button" className="chatbot-chip" onClick={() => { setInput(text); inputRef.current?.focus(); }}>{text}</button>
        ))}
      </div>
      <form className="chatbot-form" onSubmit={submit}>
        <label htmlFor="chatbot-input" className="chatbot-label">질문을 입력하세요</label>
        <input id="chatbot-input" name="question" ref={inputRef} className="chatbot-input" value={input} maxLength={MAX_QUESTION + 50} autoComplete="off"
          placeholder="예: R-006은 왜 부분 검증이야?…" aria-describedby={problem ? "chatbot-problem" : undefined}
          aria-invalid={problem ? true : undefined} onChange={(e) => setInput(e.target.value)} onKeyDown={keepIme} />
        <button type="submit" className="chatbot-send" aria-label="보내기" title="보내기" disabled={pending}>➤</button>
        {problem && <p id="chatbot-problem" className="chatbot-problem" role="alert">{problem}</p>}
      </form>
    </>
  );
}
