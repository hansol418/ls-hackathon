"""구성원 관리 어댑터(ADM-01). MemberDirectory 구현: Supabase Auth 관리 API(secret 키, 서버에만) + profiles.

비활성화는 profiles.is_active만 바꾸면 로그인 자체는 막히지 않아, Auth에도 로그인 금지(ban)를 건다. 다시 쓰게 하면 푼다.
"""

from engine.adapters.supabase_cases import SupabaseCaseAccess
from engine.adapters.supabase_rest import RestError, SupabaseRest
from engine.usecases.case_ports import StoreFailed
from engine.usecases.members import MemberChange, MemberExists, MemberInput, MemberRow

_BAN_FOREVER = "876000h"  # 약 100년. Supabase는 "영구"가 없어 긴 기간으로 막는다


class SupabaseMemberDirectory:
    def __init__(self, rest: SupabaseRest) -> None:
        self.rest = rest
        self._access = SupabaseCaseAccess(rest)

    def user_of(self, token: str | None) -> str:
        return self._access.user_of(token)

    def get(self, member_id: str) -> MemberRow | None:
        profiles = self._call("구성원 읽기(profiles)", "GET", "/rest/v1/profiles",
                              query={"id": f"eq.{member_id}", "select": "id,display_name,role,is_active"})
        if not profiles:
            return None
        user = self._call("계정 읽기(Auth)", "GET", f"/auth/v1/admin/users/{member_id}")
        return _row(user, profiles[0])

    def all(self) -> list[MemberRow]:
        users = self._call("계정 목록(Auth)", "GET", "/auth/v1/admin/users", query={"per_page": "200"}) or {}
        profiles = self._call("구성원 목록(profiles)", "GET", "/rest/v1/profiles", query={"select": "id,display_name,role,is_active"})
        by_id = {p["id"]: p for p in profiles or []}
        return [_row(u, by_id[u["id"]]) for u in users.get("users", []) if u["id"] in by_id]

    def create(self, member: MemberInput) -> str:
        body = {"email": member.email, "password": member.password, "email_confirm": True,
                "user_metadata": {"display_name": member.display_name}}
        try:
            user = self.rest.call("POST", "/auth/v1/admin/users", body=body)
        except RestError as error:
            if error.status == 422:
                raise MemberExists(member.email) from None
            raise StoreFailed("계정 만들기(Auth)", error.detail) from None
        # 가입 트리거가 profiles 행을 만든다. 역할·이름은 서버가 정한다(트리거는 연구원으로 만든다)
        self._call("구성원 역할 정하기(profiles)", "PATCH", "/rest/v1/profiles", query={"id": f"eq.{user['id']}"},
                   body={"display_name": member.display_name, "role": member.role, "is_active": True})
        return user["id"]

    def update(self, member_id: str, change: MemberChange) -> None:
        patch = {k: v for k, v in (("role", change.role), ("is_active", change.is_active)) if v is not None}
        if patch:
            self._call("구성원 바꾸기(profiles)", "PATCH", "/rest/v1/profiles", query={"id": f"eq.{member_id}"}, body=patch)
        if change.is_active is not None:
            ban = "none" if change.is_active else _BAN_FOREVER
            self._call("로그인 막기·풀기(Auth)", "PUT", f"/auth/v1/admin/users/{member_id}", body={"ban_duration": ban})

    def _call(self, where: str, method: str, path: str, **kwargs):
        try:
            return self.rest.call(method, path, **kwargs)
        except RestError as error:
            raise StoreFailed(where, error.detail) from None


def _row(user: dict, profile: dict) -> MemberRow:
    return MemberRow(user["id"], user.get("email", ""), profile.get("display_name", ""), profile.get("role", "researcher"),
                     bool(profile.get("is_active", True)), user.get("created_at", ""))
