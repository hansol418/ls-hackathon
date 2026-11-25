// 확정 이력·판정 기준표 메뉴의 DB 행 → 화면 모양(HIST-01, ADM-02). 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { toCriteriaRows, toHistoryEntries } from "./menu-mapping.ts";

test("기준표 행: 빈 값은 비우고 근거 수준·판을 그대로", () => {
  const [row] = toCriteriaRows([{ id: "k1", part_family: "common", standard: "ISO 16750-4:2023", clause: "5.1.1.1 Low temperature storage",
    condition_key: "temperature", min: -40, min_inclusive: true, max: null, max_inclusive: null, value: null, unit: "degC",
    source_url: "https://x", evidence_level: "confirmed", version_label: "v0.3" }]);
  assert.deepEqual(row, { id: "k1", partFamily: "common", standard: "ISO 16750-4:2023", clause: "5.1.1.1 Low temperature storage",
    conditionKey: "temperature", min: -40, minInclusive: true, max: undefined, maxInclusive: undefined, value: undefined, unit: "degC",
    sourceUrl: "https://x", level: "confirmed", version: "v0.3" });
});

test("기준표 숫자가 글자로 와도 숫자로, 모르는 근거 수준은 가정으로", () => {
  const [row] = toCriteriaRows([{ id: "k2", part_family: "ev_relay", standard: "s", clause: "c", condition_key: "applied_voltage",
    min: null, min_inclusive: null, max: null, max_inclusive: null, value: "1000", unit: "V", source_url: null, evidence_level: "odd",
    version_label: null }]);
  assert.equal(row.value, 1000);
  assert.equal(row.level, "assumed");
  assert.equal(row.sourceUrl, "");
});

const BASE = { confirmed_reasons: null, confirmed_missing_conditions: null, reuse_acceptance: null, confirm_mode: null, note: null,
  requirements: { req_code: "R-006", review_cases: { title: "고객 C" } }, verdicts: null, profiles: { display_name: "시연 연구원" } };

test("확정 이력: 최신이 위, 종류별 요약, AI 원본, 한국 시각", () => {
  const rows = toHistoryEntries([
    { ...BASE, id: "a", kind: "verdict_confirmed", confirmed_verdict: "partial", confirmed_reasons: ["below_criteria"], confirm_mode: "single",
      note: "메모", confirmed_at: "2026-11-25T15:10:00+00:00", verdicts: { verdict: "satisfied" } },
    { ...BASE, id: "b", kind: "reuse_recorded", confirmed_verdict: null, reuse_acceptance: "negotiating", confirmed_at: "2026-11-25T15:20:00+00:00" },
    { ...BASE, id: "c", kind: "reopened", confirmed_verdict: null, note: "Rev.D로 바뀜", confirmed_at: "2026-11-25T15:30:00+00:00" },
  ]);
  assert.deepEqual(rows.map((r) => [r.id, r.kind, r.summary]), [
    [3, "reopened", "다시 검토 열기"],
    [2, "reuse_recorded", "재사용 인정: 고객 협의 중"],
    [1, "verdict_confirmed", "판정 확정: 부분 검증 (기준값 미달)"],
  ]);
  const confirmed = rows[2];
  assert.equal(confirmed.aiVerdict, "충족");
  assert.equal(confirmed.at, "2026-11-26 00:10");
  assert.equal(confirmed.caseTitle, "고객 C");
  assert.equal(confirmed.requirementId, "R-006");
  assert.equal(confirmed.by, "시연 연구원");
  assert.equal(confirmed.note, "메모");
});

test("일괄 확정·이유 없음·이름 없음도 읽을 수 있게", () => {
  const [row] = toHistoryEntries([{ ...BASE, id: "d", kind: "verdict_confirmed", confirmed_verdict: "satisfied", confirmed_reasons: [],
    confirm_mode: "bulk", confirmed_at: "2026-11-25T01:00:00+00:00", profiles: null, requirements: null }]);
  assert.equal(row.summary, "판정 확정: 충족 (일괄)");
  assert.equal(row.by, "-");
  assert.equal(row.requirementId, "-");
});

test("기준표는 가장 최신 판만 보인다(엔진도 최신 판만 쓴다)", () => {
  const base = { part_family: "common", standard: "s", clause: "c", condition_key: "temperature", min: 1, min_inclusive: true, max: null,
    max_inclusive: null, value: null, unit: "degC", source_url: null, evidence_level: "confirmed" };
  const rows = toCriteriaRows([{ ...base, id: "old", version_label: "v0.2-2026-11-25" }, { ...base, id: "new", version_label: "v0.3-2026-11-25" }]);
  assert.deepEqual(rows.map((r) => r.id), ["new"]);
});
