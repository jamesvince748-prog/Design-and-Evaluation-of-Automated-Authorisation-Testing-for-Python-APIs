"""Finite, offline changes to result tuples. No variant is served through an endpoint."""

import csv
import hashlib

from .domain import PROTOCOL, Outcome, domain, oracle
from .fixture import records
from .selectors import EQUAL, fixed
from .service import decide


def read_csv(name):
    with (PROTOCOL / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


MODELS = read_csv("models.csv")
CONDITIONS = {
    m["id"]: {
        k: v if k in ("role", "kind", "action", "missing") else bool(int(v))
        for k, v in list(m.items())[3:-1]
        if v != "*"
    }
    for m in MODELS
}


def offline(c, base, model):
    if not c.known or any(
        getattr(c, k) != v for k, v in CONDITIONS[model["id"]].items()
    ):
        return base
    return {
        "reject": Outcome(403, False, "unchanged"),
        "show": base._replace(visible=True),
        "write": base._replace(effect="updated"),
        "remove": base._replace(effect="removed"),
        "stale": base._replace(effect="unchanged"),
    }[model["change"]]


def qualify():
    cases = list(domain())
    fixed_set = list(fixed())
    if len({c for _, c, _ in fixed_set}) != EQUAL or len(fixed_set) != EQUAL:
        raise ValueError("Check the fixed suite")
    for name, c, status in fixed_set:
        if oracle(c)[1].status != status:
            raise ValueError(f"Control disagrees for {name}")
    baselines = {}
    for c in cases:
        u, d = records(c)
        actual = decide(u if c.known else None, d, c.action)
        expected = oracle(c)[1]
        if actual != (200 if expected.status == 204 else expected.status):
            raise ValueError("Policy disagreement at " + c.key())
        baselines[c.key()] = (c, expected)
    if len(baselines) != 3456:
        raise ValueError("Domain changed")
    controls = {r["id"]: r for r in read_csv("controls.csv")}
    signatures, valid = set(), []
    for m in MODELS:
        changes = []
        for key, (c, base) in baselines.items():
            obs = offline(c, base, m)
            if obs != base:
                changes.append(key + "=" + obs.compact())
        signature = hashlib.sha256("\n".join(changes).encode()).hexdigest()
        control = controls[m["id"]]
        if (
            not changes
            or signature in signatures
            or control["case"] + "=" + control["expected_change"] not in changes
        ):
            raise ValueError("Invalid or duplicate model " + m["id"])
        signatures.add(signature)
        valid.append(
            dict(
                id=m["id"],
                family=m["family"],
                label=m["label"],
                domain=len(baselines),
                changed=len(changes),
                control=control["case"],
                eligible=True,
                signature=signature,
            )
        )
    if len(valid) != 18:
        raise ValueError("Incomplete benchmark")
    return valid
