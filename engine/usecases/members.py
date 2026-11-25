"""구성원 관리(ADM-01). 회원 가입은 없고 관리자가 계정을 만들고, 역할을 바꾸고, 비활성화한다(2026-11-26 한솔 결정 A).

삭제는 없다: 확정 이력이 확정자를 가리키므로 사람은 비활성화만 한다(ERD 3절). 관리자도 남의 검토 건은 보지 못한다.
자기 역할·활성 여부는 바꾸지 못하게 해 마지막 관리자가 스스로를 잠그는 일을 막는다.
"""

import re
from dataclasses import dataclass
from typing import Protocol

ROLES = ("researcher", "admin")
MIN_PASSWORD = 6  # Supabase Auth 최소 길이와 같다
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class MembersForbidden(Exception):
    """관리자가 아님."""


class MemberInvalid(ValueError):
    """입력이 규칙에 맞지 않음(무엇을 고칠지 문장에 담는다)."""


class MemberExists(Exception):
    """같은 이메일의 계정이 이미 있음."""


@dataclass(frozen=True)
class MemberRow:
    member_id: str
    email: str
    display_name: str
    role: str
    is_active: bool
    created_at: str


@dataclass(frozen=True)
class MemberInput:
    email: str
    display_name: str
    role: str
    password: str


@dataclass(frozen=True)
class MemberChange:
    role: str | None = None
    is_active: bool | None = None


class MemberDirectory(Protocol):
    def user_of(self, token: str | None) -> str: ...

    def get(self, member_id: str) -> MemberRow | None: ...

    def all(self) -> list[MemberRow]: ...

    def create(self, member: MemberInput) -> str: ...

    def update(self, member_id: str, change: MemberChange) -> None: ...


def _require_admin(token: str | None, directory: MemberDirectory) -> str:
    me = directory.get(directory.user_of(token))
    if me is None or me.role != "admin" or not me.is_active:
        raise MembersForbidden("구성원 관리는 관리자만 할 수 있습니다")
    return me.member_id


def list_members(token: str | None, directory: MemberDirectory) -> list[MemberRow]:
    _require_admin(token, directory)
    return sorted(directory.all(), key=lambda m: m.created_at)


def create_member(token: str | None, member: MemberInput, directory: MemberDirectory) -> str:
    _require_admin(token, directory)
    clean = MemberInput(member.email.strip().lower(), member.display_name.strip(), member.role, member.password)
    if not _EMAIL.match(clean.email):
        raise MemberInvalid("이메일 모양이 아니에요. name@company.com처럼 적어 주세요.")
    if not clean.display_name:
        raise MemberInvalid("이름을 적어 주세요. 확정 이력에 확정자로 남아요.")
    _check_role(clean.role)
    if len(clean.password) < MIN_PASSWORD:
        raise MemberInvalid(f"비밀번호는 {MIN_PASSWORD}자 이상이어야 해요.")
    return directory.create(clean)


def update_member(token: str | None, member_id: str, change: MemberChange, directory: MemberDirectory) -> None:
    me = _require_admin(token, directory)
    if member_id == me:
        raise MemberInvalid("자기 역할·사용 여부는 바꿀 수 없어요. 다른 관리자에게 부탁해 주세요.")
    if directory.get(member_id) is None:
        raise MemberInvalid("그 구성원을 찾지 못했어요. 목록을 새로 고쳐 다시 골라 주세요.")
    if change.role is not None:
        _check_role(change.role)
    directory.update(member_id, change)


def _check_role(role: str) -> None:
    if role not in ROLES:
        raise MemberInvalid("역할은 연구원(researcher)이나 관리자(admin) 중 하나예요.")
