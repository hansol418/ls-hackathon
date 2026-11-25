import assert from "node:assert/strict";
import { test } from "node:test";
import { parseOverview } from "./admin-overview.ts";

const sample = {
  members: { active: 3, inactive: 1, admin: 1, researcher: 3 },
  cases: { total: 2, finished: 0, in_progress: 2, not_started: 0 },
  requirements: { total: 32, confirmed: 2 },
  verdicts: { satisfied: 18, partial: 8, missing: 2, needs_review: 4 },
  weekly: [{ label: "11/17", confirmed: 0 }, { label: "11/24", confirmed: 2 }],
  criteria: { version: "v0.3-2026-11-25", rows: 130 },
};

test("관리자 집계를 화면 모양으로 바꾼다", () => {
  const overview = parseOverview(sample);
  assert.equal(overview.cases.inProgress, 2);
  assert.equal(overview.requirements.confirmed, 2);
  assert.equal(overview.verdicts.needs_review, 4);
  assert.deepEqual(overview.weekly.at(-1), { label: "11/24", confirmed: 2 });
  assert.deepEqual(overview.criteria, { version: "v0.3-2026-11-25", rows: 130 });
});

test("기준표가 비어 있어도(버전 null) 깨지지 않는다", () => {
  const overview = parseOverview({ ...sample, criteria: { version: null, rows: 0 } });
  assert.deepEqual(overview.criteria, { version: "", rows: 0 });
});

test("문자열 숫자도 받고, 빠진 항목이나 음수는 위치를 알려 주며 거절한다", () => {
  assert.equal(parseOverview({ ...sample, requirements: { total: "32", confirmed: "2" } }).requirements.total, 32);
  assert.throws(() => parseOverview({ ...sample, verdicts: undefined }), /verdicts 항목이 없어요/);
  assert.throws(() => parseOverview({ ...sample, weekly: undefined }), /weekly 항목이 없어요/);
  assert.throws(() => parseOverview({ ...sample, criteria: undefined }), /criteria 항목이 없어요/);
  assert.throws(() => parseOverview({ ...sample, cases: { ...sample.cases, total: -1 } }), /cases\.total/);
  assert.throws(() => parseOverview(null), /members 항목이 없어요/);
});
