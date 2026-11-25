// 아이디 로그인: Supabase Auth는 이메일이 있어야 하므로, 화면에서 받은 아이디를 바깥으로 나가지 않는 내부 주소로 바꾼다.
// .invalid는 실제로 쓸 수 없는 예약 도메인이라 메일이 나가거나 남의 주소와 겹칠 일이 없다(RFC 2606).
export const ACCOUNT_DOMAIN = "users.ieum.invalid";

const ID_RULE = /^[a-z0-9._-]{3,30}$/;

export function loginEmail(raw: string): { ok: true; email: string } | { ok: false; message: string } {
  const id = raw.trim().toLowerCase();
  if (!id) return { ok: false, message: "아이디를 입력해 주세요." };
  if (!ID_RULE.test(id)) {
    return { ok: false, message: "아이디는 영문 소문자·숫자·점(.)·밑줄(_)·하이픈(-)으로 3~30자예요. 다시 확인해 주세요." };
  }
  return { ok: true, email: `${id}@${ACCOUNT_DOMAIN}` };
}
