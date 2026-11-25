// 요구사항 추가·고치기·제외 → requirements 변경(ERD: 수정본은 새 행, 원본은 제외 표시만 바꿀 수 있음). 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { requirementChange } from "./requirement-rows.ts";

const REQ = (id: string, excluded = false) => ({ id, text: id, origin: "ai" as const, excluded, verdict: "satisfied" as const, reasons: [],
  missing: [], matchConfidence: 1, bulkExclude: [], requirementEvidence: { doc: "", where: "", quote: "", marks: [] } });
const STATE = { requirements: [REQ("R-001"), REQ("R-002", true)], confirmations: [] };
const REFS = { "R-001": { requirementId: "q1", verdictId: "v1" }, "R-002": { requirementId: "q2", verdictId: "v2" } };
const NOW = "2026-11-26T01:00:00.000Z";

test("추가는 연구원이 만든 새 행, 번호는 화면과 같은 다음 번호", () => {
  assert.deepEqual(requirementChange({ type: "add_requirement", text: " 새 요구 " }, STATE, REFS, { userId: "u1", caseId: "c1", now: NOW }),
    { kind: "insert", code: "R-003", row: { case_id: "c1", origin: "manual", req_code: "R-003", text_original: "새 요구", created_by: "u1" } });
});

test("고치기는 원본을 가리키는 수정본 새 행", () => {
  const change = requirementChange({ type: "edit_requirement", requirementId: "R-001", text: "고친 요구" }, STATE, REFS,
    { userId: "u1", caseId: "c1", now: NOW });
  assert.deepEqual(change, { kind: "insert", code: "R-003", row: { case_id: "c1", origin: "manual", req_code: "R-003",
    text_original: "고친 요구", created_by: "u1", supersedes_id: "q1" } });
});

test("제외는 본인 이름과 시각, 다시 넣기는 둘 다 비움", () => {
  assert.deepEqual(requirementChange({ type: "toggle_exclude", requirementId: "R-001" }, STATE, REFS, { userId: "u1", caseId: "c1", now: NOW }),
    { kind: "update", id: "q1", patch: { excluded_at: NOW, excluded_by: "u1" } });
  assert.deepEqual(requirementChange({ type: "toggle_exclude", requirementId: "R-002" }, STATE, REFS, { userId: "u1", caseId: "c1", now: NOW }),
    { kind: "update", id: "q2", patch: { excluded_at: null, excluded_by: null } });
});

test("빈 글은 막고, 모르는 번호·다른 동작은 바꾸지 않는다", () => {
  assert.throws(() => requirementChange({ type: "add_requirement", text: "  " }, STATE, REFS, { userId: "u1", caseId: "c1", now: NOW }), /요구사항/);
  assert.equal(requirementChange({ type: "toggle_exclude", requirementId: "R-404" }, STATE, REFS, { userId: "u1", caseId: "c1", now: NOW }), null);
  assert.equal(requirementChange({ type: "reanalyze" }, STATE, REFS, { userId: "u1", caseId: "c1", now: NOW }), null);
});
