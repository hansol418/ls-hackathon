"""구성원 관리 API(ADM-01, 관리자만). api/index.py가 300줄을 넘지 않게 따로 두고, api/ 밖에 둔다(Vercel은 api/ 안의 .py마다 함수를 만든다). 오류 모양은 index와 같다."""

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from engine.adapters.env_settings import load_dotenv
from engine.adapters.save_factory import supabase_rest
from engine.adapters.supabase_members import SupabaseMemberDirectory
from engine.usecases.members import (
    MemberChange,
    MemberDirectory,
    MemberExists,
    MemberInput,
    MemberInvalid,
    MembersForbidden,
    create_member,
    list_members,
    update_member,
)

ROOT = Path(__file__).resolve().parents[2]
router = APIRouter(prefix="/api/py/admin/members")


def member_directory() -> MemberDirectory:
    """구성원 디렉터리(Supabase Auth 관리 API + profiles, secret 키는 서버에만). 시험에서는 가짜로 바꿔 끼운다."""
    load_dotenv(ROOT / ".env")
    return SupabaseMemberDirectory(supabase_rest())


class NewMember(BaseModel):
    email: str
    display_name: str
    role: Literal["researcher", "admin"]
    password: str


class ChangeMember(BaseModel):
    role: Literal["researcher", "admin"] | None = None
    is_active: bool | None = None


def _token(authorization: str | None) -> str | None:
    return authorization[7:] if authorization and authorization.lower().startswith("bearer ") else None


@router.get("")
def members(authorization: str | None = Header(default=None), directory: MemberDirectory = Depends(member_directory)) -> JSONResponse:
    rows = list_members(_token(authorization), directory)
    return JSONResponse({"members": [{"id": m.member_id, "email": m.email, "display_name": m.display_name, "role": m.role,
                                      "is_active": m.is_active, "created_at": m.created_at} for m in rows]})


@router.post("")
def add_member(body: NewMember, authorization: str | None = Header(default=None),
               directory: MemberDirectory = Depends(member_directory)) -> JSONResponse:
    member_id = create_member(_token(authorization), MemberInput(body.email, body.display_name, body.role, body.password), directory)
    return JSONResponse({"id": member_id})


@router.patch("/{member_id}")
def change_member(member_id: str, body: ChangeMember, authorization: str | None = Header(default=None),
                  directory: MemberDirectory = Depends(member_directory)) -> JSONResponse:
    update_member(_token(authorization), member_id, MemberChange(body.role, body.is_active), directory)
    return JSONResponse({"id": member_id})


def _error(status: int, code: str, cause: str, hint: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "where": "구성원 관리", "cause": cause, "hint": hint}})


def register_members(app: FastAPI) -> None:
    app.include_router(router)

    @app.exception_handler(MembersForbidden)
    def _forbidden(_: Request, error: MembersForbidden) -> JSONResponse:
        return _error(403, "ADMIN_ONLY", str(error), "관리자 계정으로 로그인해 주세요.")

    @app.exception_handler(MemberInvalid)
    def _invalid(_: Request, error: MemberInvalid) -> JSONResponse:
        return _error(400, "MEMBER_INVALID", str(error), "입력을 고쳐 다시 저장해 주세요.")

    @app.exception_handler(MemberExists)
    def _exists(_: Request, error: MemberExists) -> JSONResponse:
        return _error(409, "MEMBER_EXISTS", f"{error}는 이미 있는 계정이에요", "다른 이메일을 쓰거나 목록에서 그 계정을 다시 사용으로 바꿔 주세요.")
