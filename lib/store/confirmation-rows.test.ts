// 확정 동작 → confirmations 행(Spec-demo-connect FR-507, ERD 4절 종류별 칸). 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { confirmationRows } from "./confirmation-rows.ts";

const REFS = { "R-001": { requirementId: "q1", verdictId: "v1" }, "R-002": { requirementId: "q2", verdictId: "v2" } };

test("개별 확정은 판정 행·확정 값·이유·빠진 조건·메모를 채운다", () => {
  const rows = confirmationRows({ type: "confirm_single", requirementId: "R-002", verdict: "missing", reasons: ["condition_subset"],
    missing: [], note: "", at: "x" }, REFS, "u1");
  assert.deepEqual(rows, [{ requirement_id: "q2", verdict_id: "v2", kind: "verdict_confirmed", confirmed_verdict: "missing",
    confirmed_reasons: ["condition_subset"], confirmed_missing_conditions: [], confirm_mode: "single", note: null, confirmed_by: "u1" }]);
});

test("일괄 확정은 충족으로, 모르는 번호는 빼고", () => {
  const rows = confirmationRows({ type: "confirm_bulk", requirementIds: ["R-001", "R-404"], at: "x" }, REFS, "u1");
  assert.equal(rows.length, 1);
  assert.equal(rows[0].confirmed_verdict, "satisfied");
  assert.equal(rows[0].confirm_mode, "bulk");
});

test("재사용 인정과 다시 열기는 판정 행·확정 값 없이", () => {
  assert.deepEqual(confirmationRows({ type: "record_reuse", requirementId: "R-001", reuse: "accepted", at: "x" }, REFS, "u1"),
    [{ requirement_id: "q1", kind: "reuse_recorded", reuse_acceptance: "accepted", confirmed_by: "u1" }]);
  assert.deepEqual(confirmationRows({ type: "reopen", requirementId: "R-001", note: "값 다시 봄", at: "x" }, REFS, "u1"),
    [{ requirement_id: "q1", kind: "reopened", note: "값 다시 봄", confirmed_by: "u1" }]);
});

test("판정 행이 없는 요구는 확정할 수 없고, 저장하지 않는 동작은 빈 목록", () => {
  assert.throws(() => confirmationRows({ type: "confirm_single", requirementId: "R-003", verdict: "satisfied", reasons: [], missing: [],
    note: "", at: "x" }, { "R-003": { requirementId: "q3", verdictId: null } }, "u1"), /판정/);
  assert.deepEqual(confirmationRows({ type: "toggle_exclude", requirementId: "R-001" }, REFS, "u1"), []);
});
