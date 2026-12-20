"""Finite study vocabulary and table-based oracle. No dependency on the service."""

import itertools
import json
from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel, ConfigDict, StrictBool

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "protocol"
RULES = json.loads((PROTOCOL / "rules.json").read_text(encoding="utf-8"))
ROLES = ("employee", "manager", "admin")
KINDS = ("note", "report")
ACTIONS = ("read", "edit", "delete")
MISSING = ("none", "owner", "department", "classification", "kind", "role")


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    role: Literal["employee", "manager", "admin"]
    kind: Literal["note", "report"]
    action: Literal["read", "edit", "delete"]
    owner: StrictBool
    same: StrictBool
    restricted: StrictBool
    clear: StrictBool
    known: StrictBool
    missing: Literal["none", "owner", "department", "classification", "kind", "role"]

    def key(self):
        bits = "".join(
            str(int(b))
            for b in (self.owner, self.same, self.restricted, self.clear, self.known)
        )
        return f"{self.role}/{self.kind}/{self.action}/{bits}/{self.missing}"


class Outcome(NamedTuple):
    status: int
    visible: bool
    effect: str

    def compact(self):
        return f"{self.status}/{'shown' if self.visible else 'hidden'}/{self.effect}"


def domain():
    for values in itertools.product(
        ROLES, KINDS, ACTIONS, *([(False, True)] * 5), MISSING
    ):
        yield Case(**dict(zip(Case.model_fields, values)))


def oracle(c):
    attrs = {**c.model_dump(), "complete": c.missing == "none"}
    for row in RULES:
        if all(attrs[k] == v for k, v in row["when"].items()):
            if row["decision"] == "challenge":
                expected = Outcome(401, False, "unchanged")
            elif row["decision"] == "deny":
                expected = Outcome(403, False, "unchanged")
            else:
                expected = {
                    "read": Outcome(200, True, "unchanged"),
                    "edit": Outcome(200, True, "updated"),
                    "delete": Outcome(204, False, "removed"),
                }[c.action]
            return row, expected
    raise ValueError("Missing default policy row")
