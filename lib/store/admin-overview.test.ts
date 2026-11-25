import assert from "node:assert/strict";
import { test } from "node:test";
import { memberRows, parseOverview } from "./admin-overview.ts";

const sample = {
  members: { active: 3, inactive: 1, admin: 1, researcher: 3 },
  cases: { total: 2, finished: 0, in_progress: 2, not_started: 0 },
  requirements: { total: 32, confirmed: 2 },
  verdicts: { satisfied: 18, partial: 8, missing: 2, needs_review: 4 },
  weekly: [{ label: "11/17", confirmed: 0 }, { label: "11/24", confirmed: 2 }],
};

test("관리자 집계를 화면 모양으로 바꾼다", () => {
  const overview = parseOverview(sample);
  assert.equal(overview.cases.inProgress, 2);
  assert.equal(overview.requirements.confirmed, 2);
  assert.equal(overview.verdicts.needs_review, 4);
  assert.deepEqual(overview.weekly.at(-1), { label: "11/24", confirmed: 2 });
});

test("문자열 숫자도 받고, 빠진 항목이나 음수는 위치를 알려 주며 거절한다", () => {
  assert.equal(parseOverview({ ...sample, requirements: { total: "32", confirmed: "2" } }).requirements.total, 32);
  assert.throws(() => parseOverview({ ...sample, verdicts: undefined }), /verdicts 항목이 없어요/);
  assert.throws(() => parseOverview({ ...sample, weekly: undefined }), /weekly 항목이 없어요/);
  assert.throws(() => parseOverview({ ...sample, cases: { ...sample.cases, total: -1 } }), /cases\.total/);
  assert.throws(() => parseOverview(null), /members 항목이 없어요/);
});

test("구성원은 사용 중이 위, 이름순이고 빈 이름과 모르는 역할을 안전하게 처리한다", () => {
  const rows = memberRows([
    { id: "1", display_name: "다연구원", role: "researcher", is_active: false },
    { id: "2", display_name: "  ", role: "researcher", is_active: true },
    { id: "3", display_name: "가관리자", role: "admin", is_active: true },
    { id: "4", display_name: "나연구원", role: "unknown", is_active: true },
  ]);
  assert.deepEqual(rows.map((row) => row.name), ["가관리자", "나연구원", "이름 없음", "다연구원"]);
  assert.equal(rows[0].role, "admin");
  assert.equal(rows[1].role, "researcher");
  assert.equal(rows[3].status, "inactive");
});
