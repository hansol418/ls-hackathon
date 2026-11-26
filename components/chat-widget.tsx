"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type RefObject } from "react";
import { caseIdFromPath } from "@/lib/chatbot/chat-rules";
import { ChatExchange } from "./chatbot/chat-exchange";
import { ChatForm } from "./chatbot/chat-form";
import { useChatSession } from "./chatbot/use-chat-session";
import "./chatbot/chatbot.css";

// 챗봇 캐릭터: LS 마스코트 엘로로(모자 글자 ELLO). 한솔이 생성형 AI로 만든 이미지로 2026-11-26 교체
const ROBOT_SRC = "/chatbot/ello.png";
const AVATAR_SRC = "/chatbot/ello-face.png"; // 대화창 머리 34px 아바타는 얼굴만 잘라 둔 이미지(몸 전체면 얼굴이 너무 작다)
const TITLE = "업무 위키 AI 도우미";

// CHAT-01 업무 위키 챗봇: 오른쪽 아래 로봇 버튼과 떠 있는 대화창(디자인·조작은 한솔의 이전 프로젝트를 따른다, 2026-11-25).
// 공용 틀에 한 번만 두고 창을 닫아도 이 컴포넌트가 살아 있어 대화·입력 중인 글·진행 중인 답이 유지된다.
// 조회만 하고 판정을 바꾸는 버튼은 두지 않는다.
export function ChatWidget() {
  const [open, setOpen] = useState(false);
  const caseId = caseIdFromPath(usePathname());
  const { entries, pending, send } = useChatSession(caseId);
  const inputRef = useRef<HTMLInputElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const robotRef = useRef<HTMLButtonElement>(null);
  useOpenBehavior(open, setOpen, inputRef, robotRef);

  useEffect(() => {
    if (open) logRef.current?.scrollTo({ top: logRef.current.scrollHeight });
  }, [entries, pending, open]);

  return (
    <div className={open ? "chatbot-root open" : "chatbot-root"}>
      <RobotButton buttonRef={robotRef} open={open} onOpen={() => setOpen(true)} />
      <section id="chatbot-panel" className="chatbot-panel" role="dialog" aria-labelledby="chatbot-title">
        <PanelHeader hasCase={caseId !== null} onClose={() => setOpen(false)} />
        <div className="chatbot-body">
          <div ref={logRef} className="chatbot-messages" role="log" aria-live="polite" aria-label="대화">
            <p className="chatbot-msg chatbot-bot">
              안녕하세요. 이 검토 건의 요구·시험 문서, 판정 기준표, 내가 확정한 이전 검토 건으로 근거와 함께 답해요.
              판정을 바꾸거나 확정하지는 못해요(확정은 대조 결과 화면에서). 대화는 창을 닫아도 남지만 새로고침하면 사라져요.
            </p>
            {entries.map((entry) => <ChatExchange key={entry.id} entry={entry} />)}
            {pending && <p className="chatbot-msg chatbot-bot chatbot-wait" role="status">문서와 판정을 찾는 중이에요… (보통 5~20초)</p>}
          </div>
        </div>
        <ChatForm caseId={caseId} pending={pending} inputRef={inputRef} onSend={send} />
      </section>
    </div>
  );
}

// 열면 입력창으로, 닫으면 로봇 버튼으로 포커스를 옮기고(로봇 버튼은 열려 있는 동안 숨겨져 있어 닫힌 뒤에 옮긴다) Esc로 닫는다.
function useOpenBehavior(open: boolean, setOpen: (value: boolean) => void,
  inputRef: RefObject<HTMLInputElement | null>, robotRef: RefObject<HTMLButtonElement | null>) {
  const wasOpen = useRef(false);
  useEffect(() => {
    if (open) inputRef.current?.focus();
    else if (wasOpen.current) robotRef.current?.focus();
    wasOpen.current = open;
  }, [open, inputRef, robotRef]);

  useEffect(() => {
    if (!open) return;
    function close(event: KeyboardEvent) {
      // 한글 조합 중 Esc나 다른 창이 이미 처리한 Esc에는 닫지 않는다
      if (event.key === "Escape" && !event.isComposing && !event.defaultPrevented) setOpen(false);
    }
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open, setOpen]);
}

function RobotButton({ buttonRef, open, onOpen }: { buttonRef: RefObject<HTMLButtonElement | null>; open: boolean; onOpen: () => void }) {
  return (
    <button ref={buttonRef} type="button" className="chatbot-fab" aria-label={`${TITLE} 열기`} title={`${TITLE} 열기`}
      aria-expanded={open} aria-controls="chatbot-panel" onClick={onOpen}>
      {/* 여백을 잘라 둔 투명 PNG 한 장을 그대로 쓴다(public/chatbot/ello.png, 416px) */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={ROBOT_SRC} alt="" className="chatbot-fab-img" width={104} height={104} />
      <span className="chatbot-fab-label">AI 도우미</span>
    </button>
  );
}

function PanelHeader({ hasCase, onClose }: { hasCase: boolean; onClose: () => void }) {
  return (
    <header className="chatbot-head">
      <div className="chatbot-head-left">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={AVATAR_SRC} alt="" className="chatbot-avatar" width={34} height={34} />
        <div>
          <h2 id="chatbot-title" className="chatbot-title">{TITLE}</h2>
          <p className="chatbot-sub">{hasCase ? "이 검토 건의 문서·판정과 기준표로 답해요" : "검토 건을 열면 그 건으로 답해요"}</p>
        </div>
      </div>
      <button type="button" className="chatbot-close" aria-label="대화창 닫기" title="닫기 (Esc)" onClick={onClose}>×</button>
    </header>
  );
}
