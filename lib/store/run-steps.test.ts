// 분석 실행 기록(step_log) → 화면 단계(Spec-demo-connect FR-505). 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { stepsFromRun } from "./run-steps.ts";

test("끝난 단계는 개수·시간, 다음 단계는 진행 중, 나머지는 기다림", () => {
  const steps = stepsFromRun({ status: "running", stepLog: [
    { step: "extract", status: "done", count: { requirements: 16, test_items: 17 }, seconds: 9.8 },
  ] });
  assert.deepEqual(steps.map((s) => s.state), ["done", "running", "waiting", "waiting"]);
  assert.equal(steps[0].detail, "요구 16개 · 시험 항목 17개 · 9.8초");
  assert.equal(steps[1].detail, "진행 중이에요");
});

test("실패한 단계는 원인을 보이고 뒤 단계는 기다림으로 남는다", () => {
  const steps = stepsFromRun({ status: "failed", stepLog: [
    { step: "extract", status: "done", count: { requirements: 3, test_items: 2 }, seconds: 5 },
    { step: "match", status: "failed", error: "Claude 연결 실패", seconds: 2 },
  ] });
  assert.deepEqual(steps.map((s) => s.state), ["done", "failed", "waiting", "waiting"]);
  assert.match(steps[1].detail, /Claude 연결 실패/);
});

test("실패했는데 실패 단계 기록이 없으면 다음 단계를 실패로, 실행 기록이 없으면 모두 기다림", () => {
  assert.deepEqual(stepsFromRun({ status: "failed", stepLog: [] }).map((s) => s.state), ["failed", "waiting", "waiting", "waiting"]);
  assert.deepEqual(stepsFromRun(null).map((s) => s.state), ["waiting", "waiting", "waiting", "waiting"]);
});

test("모두 끝나면 개수를 단위와 함께", () => {
  const steps = stepsFromRun({ status: "succeeded", stepLog: [
    { step: "extract", status: "done", count: { requirements: 1, test_items: 1 }, seconds: 1 },
    { step: "match", status: "done", count: 14, seconds: 6.5 },
    { step: "judge", status: "done", count: 16, seconds: 0.2 },
    { step: "explain", status: "done", count: 7, seconds: 7 },
  ] });
  assert.deepEqual(steps.map((s) => s.detail), ["요구 1개 · 시험 항목 1개 · 1초", "짝 14개 · 6.5초", "판정 16개 · 0.2초", "설명 7개 · 7초"]);
});
