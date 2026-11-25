// 아이디 로그인(Spec-demo-connect FR-510): 화면은 아이디만 받고 Supabase에는 고정된 내부 주소로 바꿔 넘긴다. 실행: npm test
import assert from "node:assert/strict";
import { test } from "node:test";
import { ACCOUNT_DOMAIN, loginEmail } from "./login-id.ts";

test("아이디는 앞뒤 공백을 지우고 소문자로 바꿔 내부 주소로", () => {
  assert.deepEqual(loginEmail("  Judge01 "), { ok: true, email: `judge01@${ACCOUNT_DOMAIN}` });
  assert.deepEqual(loginEmail("ieum.demo-1_a"), { ok: true, email: `ieum.demo-1_a@${ACCOUNT_DOMAIN}` });
});

test("비었거나 너무 짧거나 길거나 쓸 수 없는 글자면 이유를 알린다", () => {
  for (const bad of ["", "  ", "ab", "a".repeat(31), "한솔", "judge 01", "judge@01"]) {
    const result = loginEmail(bad);
    assert.equal(result.ok, false, bad);
    assert.match(result.ok ? "" : result.message, /아이디/);
  }
});
