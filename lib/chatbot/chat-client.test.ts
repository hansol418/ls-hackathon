// 챗봇 API 부르기(FR-414·415). 실제 네트워크 대신 가짜 fetch.
import assert from "node:assert/strict";
import { test } from "node:test";
import { askChatbot } from "./chat-client.ts";

const CASE = "3f2b8a10-1c2d-4e5f-8a9b-0c1d2e3f4a5b";
const REPLY = { answer: "R-006은 부분 검증입니다.", sources: [{ kind: "requirement", code: "R-006" }], steps: [] };

function fakeFetch(status: number, body: unknown, seen: { url?: string; init?: RequestInit }[] = []) {
  return async (url: string, init?: RequestInit) => {
    seen.push({ url, init });
    return new Response(typeof body === "string" ? body : JSON.stringify(body), { status });
  };
}

test("검토 건 주소로 토큰과 질문·기록을 보내고 답을 돌려준다", async () => {
  const seen: { url?: string; init?: RequestInit }[] = [];
  const result = await askChatbot({ caseId: CASE, question: "R-006은?", history: [{ role: "user", content: "안녕" }], token: "tok",
    fetcher: fakeFetch(200, REPLY, seen) });
  assert.deepEqual(result, { ok: true, reply: REPLY });
  assert.equal(seen[0].url, `/api/py/cases/${CASE}/chat`);
  assert.equal((seen[0].init?.headers as Record<string, string>).Authorization, "Bearer tok");
  assert.deepEqual(JSON.parse(String(seen[0].init?.body)), { question: "R-006은?", history: [{ role: "user", content: "안녕" }] });
});

test("서버 오류는 원인과 힌트 문구로 바꾼다", async () => {
  const body = { error: { code: "CHAT_LIMIT", where: "x", cause: "하루 100번을 넘었습니다", hint: "내일 다시 물어 주세요." } };
  const result = await askChatbot({ caseId: CASE, question: "q", history: [], token: "tok", fetcher: fakeFetch(429, body) });
  assert.deepEqual(result, { ok: false, message: "하루 100번을 넘었습니다. 내일 다시 물어 주세요." });
});

test("모양이 틀린 답과 연결 실패도 오류 문구로 알린다", async () => {
  const wrong = await askChatbot({ caseId: CASE, question: "q", history: [], token: "tok", fetcher: fakeFetch(200, { answer: 1 }) });
  assert.equal(wrong.ok, false);
  const broken = await askChatbot({ caseId: CASE, question: "q", history: [], token: "tok",
    fetcher: async () => { throw new TypeError("network"); } });
  assert.match(broken.ok ? "" : broken.message, /연결/);
});
