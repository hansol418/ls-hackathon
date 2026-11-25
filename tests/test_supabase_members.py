"""구성원 관리 어댑터(ADM-01): Supabase Auth 관리 API + profiles. 가짜 HTTP."""

import pytest

from engine.adapters.supabase_members import SupabaseMemberDirectory
from engine.adapters.supabase_rest import SupabaseRest
from engine.usecases.members import MemberChange, MemberExists, MemberInput
from tests.supabase_fakes import SECRET, URL, Routes, body_of, query_of

USERS = {"users": [{"id": "u-admin", "email": "admin@ls.com", "created_at": "2026-11-25T00:00:00Z"},
                   {"id": "u-demo", "email": "demo@ls.com", "created_at": "2026-11-25T01:00:00Z"}]}
PROFILES = [{"id": "u-admin", "display_name": "관리자", "role": "admin", "is_active": True},
            {"id": "u-demo", "display_name": "시연 연구원", "role": "researcher", "is_active": False}]


def directory(routes):
    return SupabaseMemberDirectory(SupabaseRest(URL, SECRET, routes))


def test_all_joins_auth_emails_with_profiles():
    rows = directory(Routes([("GET", "/auth/v1/admin/users", USERS), ("GET", "/rest/v1/profiles", PROFILES)])).all()
    assert [(m.email, m.display_name, m.role, m.is_active) for m in rows] == [
        ("admin@ls.com", "관리자", "admin", True), ("demo@ls.com", "시연 연구원", "researcher", False)]


def test_get_reads_one_profile_and_its_email():
    routes = Routes([("GET", "/rest/v1/profiles", PROFILES[:1]), ("GET", "/auth/v1/admin/users/u-admin", USERS["users"][0])])
    member = directory(routes).get("u-admin")
    assert (member.email, member.role) == ("admin@ls.com", "admin")
    assert directory(Routes([("GET", "/rest/v1/profiles", [])])).get("u-x") is None


def test_create_makes_a_confirmed_account_then_sets_role_and_name():
    routes = Routes([("POST", "/auth/v1/admin/users", {"id": "u-new"}), ("PATCH", "/rest/v1/profiles", None)])
    member_id = directory(routes).create(MemberInput("new@ls.com", "새 연구원", "admin", "abc123"))
    sent = body_of(routes.sent("POST", "/admin/users")[0])
    assert member_id == "u-new" and sent["email"] == "new@ls.com" and sent["email_confirm"] is True
    assert sent["user_metadata"] == {"display_name": "새 연구원"}
    assert body_of(routes.sent("PATCH", "/profiles")[0]) == {"display_name": "새 연구원", "role": "admin", "is_active": True}


def test_create_with_existing_email_is_member_exists():
    with pytest.raises(MemberExists):
        directory(Routes([("POST", "/auth/v1/admin/users", 422)])).create(MemberInput("demo@ls.com", "또", "researcher", "123456"))


def test_deactivate_bans_login_and_marks_profile():
    routes = Routes([("PATCH", "/rest/v1/profiles", None), ("PUT", "/auth/v1/admin/users/u-demo", {"id": "u-demo"})])
    directory(routes).update("u-demo", MemberChange(is_active=False))
    assert body_of(routes.sent("PATCH", "/profiles")[0]) == {"is_active": False}
    assert query_of(routes.sent("PATCH", "/profiles")[0])["id"] == ["eq.u-demo"]
    assert body_of(routes.sent("PUT", "/admin/users/u-demo")[0]) == {"ban_duration": "876000h"}


def test_reactivate_lifts_the_ban_and_role_only_change_does_not_touch_auth():
    routes = Routes([("PATCH", "/rest/v1/profiles", None), ("PUT", "/auth/v1/admin/users/u-demo", {"id": "u-demo"})])
    directory(routes).update("u-demo", MemberChange(is_active=True))
    assert body_of(routes.sent("PUT", "/admin/users/u-demo")[0]) == {"ban_duration": "none"}
    routes = Routes([("PATCH", "/rest/v1/profiles", None)])
    directory(routes).update("u-demo", MemberChange(role="admin"))
    assert body_of(routes.requests[0]) == {"role": "admin"} and len(routes.requests) == 1
