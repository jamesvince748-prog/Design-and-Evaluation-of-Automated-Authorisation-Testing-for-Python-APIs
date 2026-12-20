"""Local synthetic document service. The authorisation decision is made from SQLite rows."""

import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

USERS = [
    ("mia", "Mia Chen", "manager", "Design", 1),
    ("leo", "Leo Grant", "employee", "Design", 0),
    ("eva", "Eva Vale", "manager", "Research", 0),
    ("ada", "Ada Quinn", "employee", "Research", 1),
    ("sam", "Sam Lee", "admin", "Research", 1),
    ("noa", "Noa Hill", "admin", "Design", 0),
]
DOCS = [
    (
        "Atlas design review",
        "Review the navigation study before the next design workshop.",
        "leo",
        "Design",
        "report",
        0,
    ),
    (
        "Release criteria",
        "Confirm the prototype meets the agreed contrast and keyboard targets.",
        "mia",
        "Design",
        "report",
        1,
    ),
    (
        "Sketchbook",
        "Explore a smaller navigation rail for tablet layouts.",
        "mia",
        "Design",
        "note",
        0,
    ),
    (
        "Field notes",
        "Group the interview notes by task and remove duplicate labels.",
        "ada",
        "Research",
        "note",
        1,
    ),
    (
        "Research brief",
        "Compare completion time for the two document workflows.",
        "eva",
        "Research",
        "report",
        0,
    ),
    (
        "Design tokens",
        "Keep the colour samples with the type scale.",
        "leo",
        "Design",
        "note",
        0,
    ),
    (
        "Pilot measures",
        "Record the number of revisions per document.",
        "ada",
        "Research",
        "report",
        1,
    ),
    (
        "Workshop agenda",
        "Discuss the scope of the next review session.",
        "eva",
        "Research",
        "note",
        0,
    ),
    (
        "Handover summary",
        "Record the decision and the owner for each open item.",
        "noa",
        "Design",
        "report",
        0,
    ),
    (
        "Archive plan",
        "Prepare a list of archived study materials.",
        "sam",
        "Research",
        "report",
        0,
    ),
]


def decide(user, doc, action):
    if user is None:
        return 401
    if any(user[k] is None for k in ("role", "department", "clearance")) or any(
        doc[k] is None for k in ("owner", "department", "kind", "restricted")
    ):
        return 403
    if doc["restricted"] and not user["clearance"]:
        return 403
    if user["role"] == "admin":
        return 200
    if action == "delete":
        return 403
    if doc["kind"] == "note":
        return 200 if user["id"] == doc["owner"] else 403
    if doc["kind"] == "report" and user["department"] == doc["department"]:
        if action == "read" or user["role"] == "manager":
            return 200
    return 403


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(exist_ok=True, parents=True)
        with self.tx(True) as con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,name TEXT,role TEXT,department TEXT,clearance INTEGER)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY,title TEXT,body TEXT,owner TEXT,department TEXT,kind TEXT,restricted INTEGER,version INTEGER)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,account TEXT)"
            )
            if not con.execute("SELECT 1 FROM users").fetchone():
                self.populate(con)

    @contextmanager
    def tx(self, write=False):
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def populate(self, con):
        con.execute("DELETE FROM docs")
        con.execute("DELETE FROM users")
        con.executemany("INSERT INTO users VALUES(?,?,?,?,?)", USERS)
        con.executemany(
            "INSERT INTO docs VALUES(?,?,?,?,?,?,?,1)",
            [(i, *d) for i, d in enumerate(DOCS, 1)],
        )


def principal(con, req):
    return con.execute(
        "SELECT users.* FROM users JOIN sessions ON users.id=sessions.account WHERE token=?",
        (req.cookies.get("lab_session"),),
    ).fetchone()


class Patch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)
    body: str = Field(min_length=1, max_length=3000)
    version: int = Field(strict=True, ge=1)


def make_api(store):
    app = FastAPI(
        title="Authorisation Lab • Local document API",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
    )

    @app.middleware("http")
    async def local_requests(req: Request, call_next):
        origin = req.headers.get("origin")
        if req.headers.get("sec-fetch-site") == "cross-site" or (
            origin and origin != str(req.base_url).rstrip("/")
        ):
            return Response(status_code=403)
        response = await call_next(req)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
        )
        return response

    @app.get("/api/health")
    def health():
        with store.tx() as con:
            con.execute("SELECT 1 FROM docs LIMIT 1").fetchone()
        return {"service": "Authorisation Lab", "status": "ready", "database": "SQLite"}

    @app.get("/api/accounts")
    def accounts(request: Request):
        with store.tx() as con:
            u = principal(con, request)
            return {
                "current": u["id"] if u else None,
                "users": [dict(x) for x in con.execute("SELECT * FROM users")],
            }

    @app.post("/api/session/{account}")
    def session(account: str, request: Request, response: Response):
        token = secrets.token_urlsafe(24)
        with store.tx(True) as con:
            if not con.execute("SELECT 1 FROM users WHERE id=?", (account,)).fetchone():
                raise HTTPException(404, "Unknown demonstration account")
            con.execute(
                "DELETE FROM sessions WHERE token=?",
                (request.cookies.get("lab_session"),),
            )
            con.execute("INSERT INTO sessions VALUES(?,?)", (token, account))
        response.set_cookie("lab_session", token, httponly=True, samesite="strict")
        return {"account": account}

    @app.delete("/api/session")
    def sign_out(request: Request, response: Response):
        with store.tx(True) as con:
            con.execute(
                "DELETE FROM sessions WHERE token=?",
                (request.cookies.get("lab_session"),),
            )
        response.delete_cookie("lab_session")
        return {"account": None}

    @app.get("/api/documents")
    def listing(request: Request):
        with store.tx() as con:
            user = principal(con, request)
            if not user:
                raise HTTPException(401, "Select a demonstration account")
            return [
                dict(d)
                for d in con.execute("SELECT * FROM docs ORDER BY id")
                if decide(user, d, "read") == 200
            ]

    def operate(request, doc_id, action, patch=None, version=None):
        with store.tx(action != "read") as con:
            user = principal(con, request)
            if not user:
                raise HTTPException(401, "Select a demonstration account")
            row = con.execute("SELECT * FROM docs WHERE id=?", (doc_id,)).fetchone()
            if not row:
                raise HTTPException(404, "Document unavailable")
            if decide(user, row, action) != 200:
                raise HTTPException(403, "Operation denied")
            if action == "read":
                return dict(row)
            if version != row["version"]:
                raise HTTPException(409, "Version conflict. Reload this document.")
            if action == "delete":
                con.execute("DELETE FROM docs WHERE id=?", (doc_id,))
                return Response(status_code=204)
            con.execute(
                "UPDATE docs SET title=?, body=?, version=version+1 WHERE id=?",
                (patch.title, patch.body, doc_id),
            )
            return dict(
                con.execute("SELECT * FROM docs WHERE id=?", (doc_id,)).fetchone()
            )

    @app.get("/api/documents/{doc_id}")
    def read(request: Request, doc_id: int):
        return operate(request, doc_id, "read")

    @app.put("/api/documents/{doc_id}")
    def edit(request: Request, doc_id: int, patch: Patch):
        return operate(request, doc_id, "edit", patch, patch.version)

    @app.delete("/api/documents/{doc_id}")
    def delete(request: Request, doc_id: int, version: int):
        return operate(request, doc_id, "delete", version=version)

    @app.post("/api/demo/reset")
    def reset(request: Request):
        with store.tx(True) as con:
            u = principal(con, request)
            if not u or u["role"] != "admin" or not u["clearance"]:
                raise HTTPException(
                    403, "Select a cleared administrator to reset the demo."
                )
            store.populate(con)
        return {"restored": len(DOCS)}

    return app
