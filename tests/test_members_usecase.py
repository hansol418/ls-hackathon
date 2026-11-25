"""구성원 관리(ADM-01, 회원 가입 없음·관리자가 계정을 만든다, 2026-11-26 한솔 결정 A). DB는 가짜."""

import pytest

from engine.usecases.case_ports import AuthRequired
from engine.usecases.members import (
    MemberChange,
    MemberExists,
    MemberInput,
    MembersForbidden,
    MemberInvalid,
    MemberRow,
    create_member,
    list_members,
    update_member,
)

ADMIN = MemberRow("u-admin", "admin@ls.com", "관리자", "admin", True, "2026-11-25T00:00:00+00:00")
DEMO = MemberRow("u-demo", "demo@ls.com", "시연 연구원", "researcher", True, "2026-11-25T01:00:00+00:00")


class FakeDirectory:
    def __init__(self):
        self.members = {m.member_id: m for m in (ADMIN, DEMO)}
        self.created, self.updated = [], []

    def user_of(self, token):
        if token not in ("token-admin", "token-demo"):
            raise AuthRequired("토큰 없음")
        return "u-admin" if token == "token-admin" else "u-demo"

    def get(self, member_id):
        return self.members.get(member_id)

    def all(self):
        return list(self.members.values())

    def create(self, member: MemberInput):
        if any(m.email == member.email for m in self.members.values()):
            raise MemberExists(member.email)
        self.created.append(member)
        return "u-new"

    def update(self, member_id, change: MemberChange):
        self.updated.append((member_id, change))


def test_admin_lists_members_oldest_first():
    rows = list_members("token-admin", FakeDirectory())
    assert [m.email for m in rows] == ["admin@ls.com", "demo@ls.com"]


@pytest.mark.parametrize("call", [
    lambda d: list_members("token-demo", d),
    lambda d: create_member("token-demo", MemberInput("x@ls.com", "새 사람", "researcher", "123456"), d),
    lambda d: update_member("token-demo", "u-admin", MemberChange(is_active=False), d),
])
def test_researcher_cannot_manage_members(call):
    with pytest.raises(MembersForbidden):
        call(FakeDirectory())


def test_without_login_is_auth_required():
    with pytest.raises(AuthRequired):
        list_members(None, FakeDirectory())


def test_admin_creates_member_with_trimmed_lowercase_email():
    directory = FakeDirectory()
    member_id = create_member("token-admin", MemberInput("  New.Member@LS.com ", " 새 연구원 ", "researcher", "abc123"), directory)
    assert member_id == "u-new"
    assert directory.created[0] == MemberInput("new.member@ls.com", "새 연구원", "researcher", "abc123")


@pytest.mark.parametrize("bad, word", [
    (MemberInput("not-an-email", "이름", "researcher", "123456"), "이메일"),
    (MemberInput("a@ls.com", "  ", "researcher", "123456"), "이름"),
    (MemberInput("a@ls.com", "이름", "boss", "123456"), "역할"),
    (MemberInput("a@ls.com", "이름", "researcher", "12345"), "6자"),
])
def test_invalid_input_says_what_to_fix(bad, word):
    with pytest.raises(MemberInvalid) as raised:
        create_member("token-admin", bad, FakeDirectory())
    assert word in str(raised.value)


def test_duplicate_email_is_reported():
    with pytest.raises(MemberExists):
        create_member("token-admin", MemberInput("demo@ls.com", "또", "researcher", "123456"), FakeDirectory())


def test_admin_changes_role_and_active_but_not_their_own():
    directory = FakeDirectory()
    update_member("token-admin", "u-demo", MemberChange(role="admin", is_active=False), directory)
    assert directory.updated == [("u-demo", MemberChange(role="admin", is_active=False))]
    with pytest.raises(MemberInvalid, match="자기"):
        update_member("token-admin", "u-admin", MemberChange(is_active=False), directory)


def test_unknown_member_or_role_is_invalid():
    with pytest.raises(MemberInvalid):
        update_member("token-admin", "u-404", MemberChange(is_active=False), FakeDirectory())
    with pytest.raises(MemberInvalid):
        update_member("token-admin", "u-demo", MemberChange(role="boss"), FakeDirectory())
