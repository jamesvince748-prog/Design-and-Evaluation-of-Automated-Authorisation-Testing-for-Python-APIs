"""Send a document request through the same FastAPI routes, then read SQLite directly."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from .domain import Outcome, oracle
from .service import Store, make_api

EDIT = {"title": "Revised brief", "body": "Revision accepted", "version": 1}
PATH = "/api/documents/1"


def records(c):
    u = {
        "id": "actor",
        "name": "Test actor",
        "role": c.role,
        "department": "Design",
        "clearance": int(c.clear),
    }
    d = {
        "id": 1,
        "title": "Design brief",
        "body": "Original content",
        "owner": "actor" if c.owner else "peer",
        "department": "Design" if c.same else "Research",
        "kind": c.kind,
        "restricted": int(c.restricted),
        "version": 1,
    }
    if c.missing == "role":
        u["role"] = None
    elif c.missing != "none":
        d["restricted" if c.missing == "classification" else c.missing] = None
    return u, d


def snapshot(con):
    row = con.execute("SELECT * FROM docs WHERE id=1").fetchone()
    return dict(row) if row else None


def observe(before, after, res):
    revised = {**before, **EDIT, "version": 2}
    effect = (
        "removed"
        if after is None
        else "unchanged"
        if after == before
        else "updated"
        if after == revised
        else "unexpected"
    )
    visible = False
    if res.status_code == 200:
        visible = True
        if res.json() != (revised if effect == "updated" else before):
            return Outcome(200, True, "response-mismatch")
    elif res.status_code == 204:
        visible = bool(res.content)
    elif res.status_code in (401, 403):
        # Any additional response data fails the agreed refusal contract.
        msg = (
            "Operation denied"
            if res.status_code == 403
            else "Select a demonstration account"
        )
        visible = res.json() != {"detail": msg}
    else:
        raise RuntimeError(f"Unexpected fixture response {res.status_code}")
    return Outcome(res.status_code, visible, effect)


@contextmanager
def harness():
    with TemporaryDirectory() as folder:
        store = Store(Path(folder) / "fixture.sqlite")
        with TestClient(make_api(store)) as client:
            with store.tx(True) as con:
                con.execute("DELETE FROM docs")
                con.execute("DELETE FROM users")
                con.execute(
                    "INSERT INTO users VALUES('peer','Test peer','employee','Research',0)"
                )
                con.execute("INSERT INTO sessions VALUES('fixture','actor')")

            def execute(c):
                row, expected = oracle(c)
                u, d = records(c)
                with store.tx(True) as con:
                    con.execute(
                        "INSERT OR REPLACE INTO users VALUES(?,?,?,?,?)",
                        tuple(u.values()),
                    )
                    con.execute(
                        "INSERT OR REPLACE INTO docs VALUES(?,?,?,?,?,?,?,?)",
                        tuple(d.values()),
                    )
                    before = snapshot(con)
                client.cookies.clear()
                if c.known:
                    client.cookies.set("lab_session", "fixture")
                method = {"read": "GET", "edit": "PUT", "delete": "DELETE"}[c.action]
                url = PATH + ("?version=1" if c.action == "delete" else "")
                start = perf_counter()
                res = client.request(
                    method, url, **({"json": EDIT} if c.action == "edit" else {})
                )
                elapsed = round(1000 * (perf_counter() - start), 3)
                with store.tx() as con:
                    after = snapshot(con)
                actual = observe(before, after, res)
                return {
                    "case": c.model_dump(),
                    "rule": row["id"],
                    "reason": row["text"],
                    "method": method,
                    "path": url,
                    "expected": expected._asdict(),
                    "actual": actual._asdict(),
                    "match": expected == actual,
                    "before": before,
                    "after": after,
                    "response": res.json() if res.content else None,
                    "payload": EDIT if c.action == "edit" else None,
                    "ms": elapsed,
                }

            yield execute
