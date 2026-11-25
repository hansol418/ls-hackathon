// 챗봇 화면 규칙(Spec-chatbot FR-413~415, SC-408). 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  addTurns,
  caseIdFromPath,
  checkQuestion,
  errorText,
  MAX_HISTORY,
  MAX_QUESTION,
  parseReply,
  sourceLabel,
  stepLabel,
} from "./chat-rules.ts";

const CASE = "3f2b8a10-1c2d-4e5f-8a9b-0c1d2e3f4a5b";

test("빈 질문과 너무 긴 질문은 보내지 않는다", () => {
  assert.equal(checkQuestion("   ").ok, false);
  const long = checkQuestion("가".repeat(MAX_QUESTION + 1));
  assert.equal(long.ok, false);
  assert.match(long.ok ? "" : long.message, /2000자/);
  assert.deepEqual(checkQuestion("  R-006은?  "), { ok: true, question: "R-006은?" });
});

test("검토 건 상세 주소에서만 검토 건 번호를 읽는다", () => {
  assert.equal(caseIdFromPath(`/reviews/${CASE}`), CASE);
  assert.equal(caseIdFromPath(`/reviews/${CASE}/`), CASE);
  assert.equal(caseIdFromPath(`/cases/${CASE}`), CASE);
  assert.equal(caseIdFromPath("/reviews/rc-2026-014"), null); // 예시 데이터 번호
  assert.equal(caseIdFromPath("/reviews"), null);
  assert.equal(caseIdFromPath(null), null);
});

test("근거는 종류별로 사람이 읽는 이름으로 보인다", () => {
  assert.equal(sourceLabel({ kind: "requirement", code: "R-006" }), "요구 R-006");
  assert.equal(sourceLabel({ kind: "test_item", code: "T-07" }), "시험 T-07");
  assert.equal(sourceLabel({ kind: "criterion", standard: "ISO 16750-4:2023", clause: "5.1.1.1 Low temperature storage" }),
    "기준표 ISO 16750-4:2023 · 5.1.1.1 Low temperature storage");
  assert.equal(sourceLabel({ kind: "history", case_title: "이전 건 B사", code: "R-003" }), "이전 건 「이전 건 B사」 R-003");
});

test("찾은 단계는 도구 이름 대신 한국어와 입력값으로 보인다", () => {
  assert.equal(stepLabel({ tool: "lookup_requirement", input: { code: "R-006" } }), "요구 조회 · R-006");
  assert.equal(stepLabel({ tool: "list_requirements", input: {} }), "판정 목록");
  assert.equal(stepLabel({ tool: "lookup_criteria", input: { standard: "16750-4", keyword: "storage", condition_key: "" } }),
    "기준표 조회 · 16750-4, storage");
  assert.equal(stepLabel({ tool: "unknown_tool", input: {} }), "unknown_tool");
});

test("대화 기록은 최근 것만 남기고 서버 모양(role, content)을 쓴다", () => {
  let turns = addTurns([], "질문1", "답1");
  assert.deepEqual(turns, [{ role: "user", content: "질문1" }, { role: "assistant", content: "답1" }]);
  for (let i = 0; i < 20; i += 1) turns = addTurns(turns, `q${i}`, `a${i}`);
  assert.equal(turns.length, MAX_HISTORY);
  assert.deepEqual(turns.at(-1), { role: "assistant", content: "a19" });
});

test("서버 응답 모양을 검사한다", () => {
  const good = { answer: "답", sources: [{ kind: "requirement", code: "R-001" }], steps: [{ tool: "list_requirements", input: {} }] };
  assert.deepEqual(parseReply(good), good);
  assert.equal(parseReply({ answer: "답" }), null);
  assert.equal(parseReply({ ...good, sources: [{ kind: "mail", id: "x" }] }), null);
  assert.equal(parseReply(null), null);
});

test("오류는 서버가 준 원인과 힌트를 그대로 보이고, 없으면 상태별 문구를 쓴다", () => {
  const body = { error: { code: "CHAT_LIMIT", where: "오늘 질문 수", cause: "하루 100번을 넘었습니다", hint: "내일 다시 물어 주세요." } };
  assert.equal(errorText(429, body), "하루 100번을 넘었습니다. 내일 다시 물어 주세요.");
  assert.match(errorText(401, null), /다시 로그인/);
  assert.match(errorText(404, "not json"), /검토 건/);
  assert.match(errorText(0, null), /연결/);
  assert.match(errorText(500, {}), /잠시 뒤/);
});
