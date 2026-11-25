import assert from "node:assert/strict";
import { test } from "node:test";
import { criteriaRows, historyEntries, type HistoryRow } from "./admin-mapping.ts";

const base = {
  confirmed_reasons: null, reuse_acceptance: null, confirm_mode: null, note: null,
  requirements: { req_code: "R-006", review_cases: { title: "시연 검토 건" } },
  verdicts: { verdict: "partial" }, profiles: { display_name: "시연 연구원" },
};

test("확정 이력은 최신이 위이고 종류마다 요약 글이 다르다", () => {
  const rows: HistoryRow[] = [
    { ...base, id: "1", kind: "verdict_confirmed", confirmed_verdict: "partial", confirmed_reasons: ["below_criteria"], confirm_mode: "single", confirmed_at: "2026-11-25T10:00:00Z" },
    { ...base, id: "2", kind: "reuse_recorded", confirmed_verdict: null, reuse_acceptance: "negotiating", confirmed_at: "2026-11-25T11:00:00Z" },
    { ...base, id: "3", kind: "reopened", confirmed_verdict: null, note: "사양 변경", confirmed_at: "2026-11-25T12:00:00Z" },
  ];
  const entries = historyEntries(rows);
  assert.deepEqual(entries.map((e) => e.summary), ["다시 검토 열기", "재사용 인정: 고객 협의 중", "판정 확정: 부분 검증 (기준값 미달)"]);
  assert.equal(entries[0].note, "사양 변경");
  assert.equal(entries[2].aiVerdict, "부분 검증");
});

test("확정 이력의 시각은 한국 시간이고 일괄 확정은 표시한다", () => {
  const [entry] = historyEntries([{ ...base, id: "1", kind: "verdict_confirmed", confirmed_verdict: "satisfied", confirm_mode: "bulk", confirmed_at: "2026-11-25T16:30:00Z" }]);
  assert.equal(entry.at, "2026-11-26 01:30");
  assert.equal(entry.summary, "판정 확정: 충족 (일괄)");
});

test("검토 건이나 확정자가 비어도 이력은 깨지지 않는다", () => {
  const [entry] = historyEntries([{ ...base, id: "1", kind: "reopened", confirmed_verdict: null, requirements: null, profiles: null, verdicts: null, confirmed_at: "2026-11-25T10:00:00Z" }]);
  assert.equal(entry.caseTitle, "(삭제된 검토 건)");
  assert.equal(entry.by, "이름 없음");
  assert.equal(entry.aiVerdict, undefined);
});

test("판정 기준표는 숫자 문자열과 빈 칸을 화면 모양으로 바꾼다", () => {
  const [row] = criteriaRows([{
    id: "c1", part_family: "ev_relay", standard: "ISO 16750-4", clause: "5.1", condition_key: "temperature",
    min: "-40", min_inclusive: true, max: 85, max_inclusive: false, value: null, unit: "degC", source_url: null,
    evidence_level: "confirmed", version_label: "v0.3-2026-11-25",
  }]);
  assert.equal(row.min, -40);
  assert.equal(row.max, 85);
  assert.equal(row.value, undefined);
  assert.equal(row.sourceUrl, "");
  assert.equal(row.level, "confirmed");
});
