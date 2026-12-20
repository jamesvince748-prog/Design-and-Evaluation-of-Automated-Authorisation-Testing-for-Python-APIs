from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from lab.app import make_workspace
from lab.fixture import EDIT, harness
from lab.selectors import fixed
from lab.service import Store, make_api

NAMED = list(fixed())


@pytest.fixture
def client(tmp_path):
    with TestClient(make_workspace(tmp_path / "demo.sqlite")) as c:
        yield c


@pytest.mark.parametrize("name,case,status", NAMED, ids=[n for n, _, _ in NAMED])
def test_named_request(name, case, status):
    with harness() as execute:
        result = execute(case)
    assert result["match"] and result["actual"]["status"] == status, name
    if status in (401, 403):
        assert result["after"] == result["before"]
        assert set(result["response"]) == {"detail"}
    if status == 204:
        assert result["after"] is None and result["response"] is None
    if status == 200 and case.action == "edit":
        assert (
            result["response"]
            == result["after"]
            == {**result["before"], **EDIT, "version": 2}
        )


def test_scroll_and_logout(client):
    assert client.get("/api/documents").status_code == 401
    assert client.post("/api/session/mia").status_code == 200
    docs = client.get("/api/documents").json()
    assert [d["id"] for d in docs] == [1, 2, 3, 9]
    assert all(client.get(f"/api/documents/{d['id']}").json() == d for d in docs)
    client.delete("/api/session")
    assert client.get("/api/documents/1").status_code == 401


def test_stale_edit_and_delete(client):
    client.post("/api/session/sam")
    path = "/api/documents/1"
    assert client.put(path, json=EDIT).json()["version"] == 2
    assert client.put(path, json=EDIT).status_code == 409
    assert client.delete(path + "?version=1").status_code == 409
    assert client.get(path).json()["version"] == 2


def test_two_writers(tmp_path):
    app = make_api(Store(tmp_path / "edits.sqlite"))
    ready = Barrier(2)

    def save(account):
        with TestClient(app) as c:
            c.post("/api/session/" + account)
            ready.wait(timeout=8)
            return c.put(
                "/api/documents/1", json={**EDIT, "title": account}
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(save, ["sam", "mia"])) == [200, 409]


def test_restart_persistence(tmp_path):
    file = tmp_path / "saved.sqlite"
    with TestClient(make_api(Store(file))) as c:
        c.post("/api/session/mia")
        c.put("/api/documents/1", json=EDIT)
    with TestClient(make_api(Store(file))) as c:
        c.post("/api/session/mia")
        assert c.get("/api/documents/1").json()["title"] == EDIT["title"]


def test_account_switch_and_limits(client):
    assert client.post("/api/session/absent").status_code == 404
    client.post("/api/session/mia")
    client.post("/api/session/leo")
    assert client.get("/api/documents/2").status_code == 403
    assert client.put("/api/documents/1", json=EDIT).status_code == 403
    assert client.post("/api/demo/reset").status_code == 403


def test_delete_and_reset(client):
    client.post("/api/session/sam")
    assert len(client.get("/api/documents").json()) == 10
    assert client.delete("/api/documents/1?version=1").status_code == 204
    assert client.get("/api/documents/1").status_code == 404
    assert client.post("/api/demo/reset").json()["restored"] == 10
    assert client.get("/api/documents/1").json()["version"] == 1


def test_payload_contract(client):
    client.post("/api/session/mia")
    for changes in [
        {"title": "   "},
        {"body": "x" * 3001},
        {"version": 0},
        {"owner": "mia"},
    ]:
        assert (
            client.put("/api/documents/1", json={**EDIT, **changes}).status_code == 422
        )


def test_demo_fixture_isolation(client):
    client.post("/api/session/leo")
    before = client.get("/api/documents").json()
    assert (
        client.post("/api/check", json=NAMED[14][1].model_dump()).json()["after"]
        is None
    )
    assert client.get("/api/documents").json() == before


def test_local_contract(client):
    assert client.get("/api/health").json()["status"] == "ready"
    assert client.get("/api/evidence/unknown").status_code == 404
    assert (
        client.get("/api/health", headers={"host": "invalid.example"}).status_code
        == 400
    )
    assert client.post("/api/check", json={}).status_code == 422
    assert (
        client.post(
            "/api/session/leo", headers={"origin": "https://other.invalid"}
        ).status_code
        == 403
    )


def test_ordered_protocol(client):
    p = client.get("/api/protocol").json()
    assert len(p["cases"]) == 36 and [r["id"] for r in p["rules"]] == [
        f"R{i:02}" for i in range(1, 10)
    ]
