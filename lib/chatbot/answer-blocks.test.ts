// 답 글(마크다운 일부)을 화면 블록으로 나누기(SC-408). 라이브러리 없이 문단·목록·표·굵게만 다룬다.
import assert from "node:assert/strict";
import { test } from "node:test";
import { answerBlocks, inlineSpans } from "./answer-blocks.ts";

test("굵게 표시를 글 조각으로 나눈다", () => {
  assert.deepEqual(inlineSpans("R-006은 **부분 검증**입니다"), [
    { text: "R-006은 ", bold: false },
    { text: "부분 검증", bold: true },
    { text: "입니다", bold: false },
  ]);
  assert.deepEqual(inlineSpans("**닫히지 않은 굵게"), [{ text: "**닫히지 않은 굵게", bold: false }]);
});

test("문단, 목록, 표를 나누고 빈 줄은 문단 경계로 쓴다", () => {
  const text = [
    "부분 검증은 4건입니다.",
    "",
    "- **R-006** 절연저항",
    "* R-007 내전압",
    "",
    "| 요구 | 시험 |",
    "|---|---|",
    "| R-006 | T-07 |",
    "근거: R-006",
  ].join("\n");
  const blocks = answerBlocks(text);
  assert.deepEqual(blocks.map((b) => b.type), ["paragraph", "list", "table", "paragraph"]);
  const list = blocks[1];
  assert.equal(list.type === "list" && list.items.length, 2);
  const table = blocks[2];
  assert.deepEqual(table.type === "table" && table.rows.map((row) => row.map((cell) => cell.map((s) => s.text).join(""))),
    [["요구", "시험"], ["R-006", "T-07"]]);
});

test("빈 답은 블록이 없다", () => {
  assert.deepEqual(answerBlocks("  \n "), []);
});
