"""No imports of model definitions or control data. Capture sequences before scoring."""

import csv

from hypothesis import Phase, given, seed, settings
from hypothesis import strategies as st

from .domain import ACTIONS, KINDS, MISSING, PROTOCOL, ROLES, Case

SEEDS = tuple(range(1, 21))
NATIVE, EQUAL = 96, 36
FLAGS = ("owner", "same", "restricted", "clear", "known")


def fixed():
    with (PROTOCOL / "fixed.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            for flag in FLAGS:
                row[flag] = {"0": False, "1": True}[row[flag]]
            name, expected = row.pop("name"), int(row.pop("expected"))
            yield name, Case(**row), expected


@st.composite
def cases(draw):
    return Case(
        role=draw(st.sampled_from(ROLES)),
        kind=draw(st.sampled_from(KINDS)),
        action=draw(st.sampled_from(ACTIONS)),
        owner=draw(st.booleans()),
        same=draw(st.booleans()),
        restricted=draw(st.booleans()),
        clear=draw(st.booleans()),
        known=draw(st.integers(0, 9)) != 9,
        missing=draw(st.sampled_from(["none"] * 30 + list(MISSING[1:]))),
    )


def generated(number, limit=NATIVE):
    out = []

    @seed(number)
    @settings(max_examples=limit, database=None, deadline=None, phases=[Phase.generate])
    @given(cases())
    def collect(c):
        out.append(c)

    collect()
    if len(out) != limit:
        raise RuntimeError("Incomplete sequence")
    return out
