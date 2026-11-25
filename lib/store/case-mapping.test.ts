// DB 행 → 화면 모양(Spec-demo-connect FR-503·506·507, SC-501). 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { caseSummary, kstMinute, resultRunOf, sourceText, toConfirmations, toRequirements, weeklyConfirmed, type DetailRows } from "./case-mapping.ts";

const CASE_ROW = {
  id: "c1", title: "고객 C 신규", kind: "carry_over", base_product_name: "EVR-100", created_at: "2026-11-25T15:30:00+00:00",
  requirements: [
    { id: "q1", excluded_at: null, verdicts: [{ verdict: "satisfied" }], confirmations: [] },
    { id: "q2", excluded_at: null, verdicts: [{ verdict: "partial" }],
      confirmations: [{ kind: "verdict_confirmed", confirmed_verdict: "missing", confirmed_at: "2026-11-25T01:00:00+00:00" }] },
    { id: "q3", excluded_at: null, verdicts: [{ verdict: "partial" }],
      confirmations: [{ kind: "verdict_confirmed", confirmed_verdict: "satisfied", confirmed_at: "2026-11-25T01:00:00+00:00" },
        { kind: "reopened", confirmed_verdict: null, confirmed_at: "2026-11-25T02:00:00+00:00" }] },
    { id: "q4", excluded_at: "2026-11-25T03:00:00+00:00", verdicts: [{ verdict: "missing" }], confirmations: [] },
    { id: "q5", excluded_at: null, verdicts: [], confirmations: [] },
  ],
};

test("목록 요약은 확정 값을 먼저 세고, 다시 연 것은 AI 판정으로, 제외·판정 없음은 빼고, 날짜는 한국 날짜", () => {
  const item = caseSummary(CASE_ROW);
  assert.deepEqual(item.counts, { satisfied: 1, partial: 1, missing: 1, needs_review: 0 });
  assert.equal(item.confirmed, 1);
  assert.equal(item.updatedAt, "2026-11-26");
  assert.equal(item.baseProduct, "EVR-100");
  assert.equal(caseSummary({ ...CASE_ROW, kind: "same_project", base_product_name: null }).baseProduct, undefined);
});

test("출처는 문서·절·시트·행·판을 사람이 읽는 글로", () => {
  assert.equal(sourceText({ document_id: "HVR-C-2026", section: "4.2.1", version: "Rev.A" }), "HVR-C-2026 4.2.1절 Rev.A");
  assert.equal(sourceText({ document_id: "DVPR-B", sheet: "DVP&R", row: 14 }), "DVPR-B DVP&R 시트 14행");
  assert.equal(sourceText(null), "");
});

test("한국 시각 분 단위", () => {
  assert.equal(kstMinute("2026-11-25T15:05:00+00:00"), "2026-11-26 00:05");
});

const DETAIL: DetailRows = {
  requirements: [
    { id: "q2", req_code: "R-002", text_original: "Insulation 100 MΩ at 1,000 V DC", origin: "ai", excluded_at: null,
      source_location: { document_id: "HVR-C", section: "4.2.1" } },
    { id: "q1", req_code: "R-001", text_original: "-40 °C storage 24 h", origin: "ai", excluded_at: null,
      source_location: { document_id: "HVR-C", section: "4.1.1" } },
  ],
  tests: [
    { id: "t7", test_code: "T-07", text_original: "절연저항 DC 500 V", result: "pass", source_location: { document_id: "DVPR-B", sheet: "DVP&R", row: 14 } },
    { id: "t8", test_code: "T-08", text_original: "보조 시험", result: "not_recorded", source_location: { document_id: "DVPR-B", row: 15 } },
  ],
  verdicts: [
    { id: "v2", requirement_id: "q2", verdict: "partial", reasons: ["below_criteria"],
      missing_conditions: [{ key: "applied_voltage", min: 500, min_inclusive: false, max: 1000, max_inclusive: true, unit: "V" }],
      evidence: { used_test_item_ids: ["T-07"], notes: ["메모"] }, explanation: "설명", risk: "위험", bulk_exclude_reasons: [] },
  ],
  matches: [
    { requirement_id: "q2", test_item_id: "t8", confidence: 0.6 },
    { requirement_id: "q2", test_item_id: "t7", confidence: 0.92 },
  ],
};

test("요구는 번호 순, 판정·이유·빠진 조건·근거·짝 시험(확신도 높은 순)을 화면 모양으로", () => {
  const rows = toRequirements(DETAIL);
  assert.deepEqual(rows.map((r) => r.id), ["R-001", "R-002"]);
  const [first, second] = rows;
  assert.equal(first.verdict, "needs_review"); // 판정 행이 없으면(설명 전) 확인 필요로 보인다
  assert.equal(second.verdict, "partial");
  assert.deepEqual(second.reasons, ["below_criteria"]);
  assert.equal(second.missing[0].key, "applied_voltage");
  assert.equal(second.matchConfidence, 0.92);
  assert.deepEqual(second.usedTestItemIds, ["T-07"]);
  assert.deepEqual(second.engineNotes, ["메모"]);
  assert.deepEqual(second.requirementEvidence, { doc: "HVR-C", where: "4.2.1절", quote: "Insulation 100 MΩ at 1,000 V DC", marks: [] });
  assert.deepEqual(second.testEvidence?.map((t) => [t.testId, t.result, t.where]), [["T-07", "pass", "DVP&R 시트 14행"], ["T-08", "not_recorded", "15행"]]);
  assert.equal(second.explanation, "설명");
  assert.equal(first.testEvidence, undefined);
});

test("확정 이력은 시각 순, 요구 번호로, 종류별 칸을 화면 모양으로", () => {
  const codes = { q1: "R-001", q2: "R-002" };
  const rows = toConfirmations([
    { requirement_id: "q2", kind: "reopened", confirmed_verdict: null, confirmed_reasons: null, confirmed_missing_conditions: null,
      reuse_acceptance: null, confirm_mode: null, note: "다시", confirmed_at: "2026-11-25T02:00:00+00:00" },
    { requirement_id: "q2", kind: "verdict_confirmed", confirmed_verdict: "missing", confirmed_reasons: ["condition_subset"],
      confirmed_missing_conditions: [], reuse_acceptance: null, confirm_mode: "single", note: null, confirmed_at: "2026-11-25T01:00:00+00:00" },
    { requirement_id: "q9", kind: "reuse_recorded", confirmed_verdict: null, confirmed_reasons: null, confirmed_missing_conditions: null,
      reuse_acceptance: "accepted", confirm_mode: null, note: null, confirmed_at: "2026-11-25T03:00:00+00:00" },
  ], codes);
  assert.deepEqual(rows.map((r) => [r.id, r.requirementId, r.kind]), [[1, "R-002", "verdict_confirmed"], [2, "R-002", "reopened"]]);
  assert.equal(rows[0].verdict, "missing");
  assert.equal(rows[0].mode, "single");
  assert.equal(rows[0].at, "2026-11-25 10:00");
  assert.equal(rows[1].note, "다시");
});

test("주별 확정 수는 한국 날짜 월요일 기준 최근 6주, 판정 확정만 센다", () => {
  const rows = [{ ...CASE_ROW, requirements: [
    { id: "a", excluded_at: null, verdicts: [], confirmations: [
      { kind: "verdict_confirmed", confirmed_verdict: "satisfied", confirmed_at: "2026-11-24T01:00:00+00:00" }, // 11/24(화) 주
      { kind: "reopened", confirmed_verdict: null, confirmed_at: "2026-11-24T02:00:00+00:00" },
      { kind: "verdict_confirmed", confirmed_verdict: "missing", confirmed_at: "2026-11-15T16:00:00+00:00" }, // 한국 11/16(월)
      { kind: "verdict_confirmed", confirmed_verdict: "missing", confirmed_at: "2026-09-01T00:00:00+00:00" }, // 6주 밖
    ] },
  ] }];
  const weeks = weeklyConfirmed(rows, new Date("2026-11-25T03:00:00+00:00"));
  assert.equal(weeks.length, 6);
  assert.deepEqual(weeks.at(-1), { label: "11/23", confirmed: 1 });
  assert.deepEqual(weeks.at(-2), { label: "11/16", confirmed: 1 });
  assert.equal(weeks[0].label, "10/19");
});

test("수정본이 있는 원본은 제외로 보이고, 수정본은 원본 번호를 가리키며 판정 행이 없으면 확인 필요", () => {
  const rows = toRequirements({ ...DETAIL, requirements: [...DETAIL.requirements,
    { id: "q3", req_code: "R-003", text_original: "고친 요구", origin: "manual", excluded_at: null, supersedes_id: "q1", source_location: null }] });
  const original = rows.find((r) => r.id === "R-001");
  const edited = rows.find((r) => r.id === "R-003");
  assert.equal(original?.excluded, true);
  assert.equal(edited?.supersedes, "R-001");
  assert.equal(edited?.origin, "manual");
  assert.equal(edited?.verdict, "needs_review");
  assert.deepEqual(edited?.requirementEvidence, { doc: "연구원이 직접 추가", where: "-", quote: "고친 요구", marks: [] });
});

test("다시 분석해 판정이 여러 실행에 있으면 가장 최근 성공 실행의 판정만 센다", () => {
  const row = { ...CASE_ROW,
    analysis_runs: [{ id: "run-1", status: "succeeded", started_at: "2026-11-25T01:00:00+00:00" },
      { id: "run-2", status: "succeeded", started_at: "2026-11-26T01:00:00+00:00" },
      { id: "run-3", status: "failed", started_at: "2026-11-26T02:00:00+00:00" }],
    requirements: [{ id: "q1", excluded_at: null, confirmations: [],
      verdicts: [{ verdict: "missing", run_id: "run-1" }, { verdict: "satisfied", run_id: "run-2" }, { verdict: "partial", run_id: "run-3" }] }] };
  assert.deepEqual(caseSummary(row).counts, { satisfied: 1, partial: 0, missing: 0, needs_review: 0 });
});

test("보일 판정의 실행: 성공 실행이 있으면 그것, 없으면 판정 단계가 끝난 진행 중 실행(설명은 나중에 붙음)", () => {
  const judged = { id: "run-2", status: "running" as const, stepLog: [{ step: "extract", status: "done" }, { step: "match", status: "done" }, { step: "judge", status: "done" }] };
  const reading = { id: "run-2", status: "running" as const, stepLog: [{ step: "extract", status: "done" }] };
  assert.equal(resultRunOf("run-1", judged), "run-1"); // 다시 분석 중에는 이전 성공 결과를 그대로 보인다
  assert.equal(resultRunOf(undefined, judged), "run-2");
  assert.equal(resultRunOf(undefined, reading), null);
  assert.equal(resultRunOf(undefined, { ...judged, status: "failed" as const }), null);
  assert.equal(resultRunOf(undefined, null), null);
});
