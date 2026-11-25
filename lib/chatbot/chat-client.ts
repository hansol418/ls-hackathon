// 챗봇 API 부르기(어댑터). 화면은 이 함수만 알고, 주소·머리글·오류 모양은 여기서만 다룬다.
import { errorText, parseReply, type ChatReply, type ChatTurn } from "./chat-rules.ts";

export type AskResult = { ok: true; reply: ChatReply } | { ok: false; message: string };
type Fetcher = (url: string, init?: RequestInit) => Promise<Response>;

const TIMEOUT_MS = 120_000; // 한 질문은 보통 5~20초. 드물게 오래 걸린 사례(88초)가 있어 넉넉히 둔다(docs/wiki-chat.md)

export async function askChatbot(request: {
  caseId: string;
  question: string;
  history: ChatTurn[];
  token: string;
  fetcher?: Fetcher;
}): Promise<AskResult> {
  const fetcher = request.fetcher ?? ((url, init) => fetch(url, init));
  try {
    const response = await fetcher(`/api/py/cases/${encodeURIComponent(request.caseId)}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${request.token}` },
      body: JSON.stringify({ question: request.question, history: request.history }),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) return { ok: false, message: errorText(response.status, body) };
    const reply = parseReply(body);
    return reply ? { ok: true, reply } : { ok: false, message: errorText(500, null) };
  } catch {
    return { ok: false, message: errorText(0, null) };
  }
}
