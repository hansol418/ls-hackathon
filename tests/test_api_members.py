"""구성원 관리 API(ADM-01). 디렉터리는 가짜."""

import pytest
from fastapi.testclient import TestClient

from api.index import app
from engine.adapters.members_api import member_directory
from tests.test_members_usecase import FakeDirectory

client = TestClient(app)
ADMIN = {"Authorization": "Bearer token-admin"}
DEMO = {"Authorization": "Bearer token-demo"}


@pytest.fixture()
def directory():
    fake = FakeDirectory()
    app.dependency_overrides[member_directory] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


def test_admin_lists_members(directory):
    body = client.get("/api/py/admin/members", headers=ADMIN).json()
    assert [m["email"] for m in body["members"]] == ["admin@ls.com", "demo@ls.com"]
    assert set(body["members"][0]) == {"id", "email", "display_name", "role", "is_active", "created_at"}


def test_researcher_gets_403_and_no_login_401(directory):
    response = client.get("/api/py/admin/members", headers=DEMO)
    assert response.status_code == 403 and response.json()["error"]["code"] == "ADMIN_ONLY"
    assert client.get("/api/py/admin/members").status_code == 401


def test_create_member_and_errors(directory):
    ok = client.post("/api/py/admin/members", headers=ADMIN,
                     json={"email": "new@ls.com", "display_name": "새 연구원", "role": "researcher", "password": "123456"})
    assert ok.status_code == 200 and ok.json()["id"] == "u-new"
    bad = client.post("/api/py/admin/members", headers=ADMIN,
                      json={"email": "nope", "display_name": "x", "role": "researcher", "password": "123456"})
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "MEMBER_INVALID"
    dup = client.post("/api/py/admin/members", headers=ADMIN,
                      json={"email": "demo@ls.com", "display_name": "또", "role": "researcher", "password": "123456"})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "MEMBER_EXISTS"


def test_update_member(directory):
    response = client.patch("/api/py/admin/members/u-demo", headers=ADMIN, json={"is_active": False})
    assert response.status_code == 200 and directory.updated[0][1].is_active is False
    self_change = client.patch("/api/py/admin/members/u-admin", headers=ADMIN, json={"role": "researcher"})
    assert self_change.status_code == 400
