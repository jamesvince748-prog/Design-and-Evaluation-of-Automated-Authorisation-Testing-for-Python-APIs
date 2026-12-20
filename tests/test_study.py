import pytest
from hypothesis import given, settings

from lab.benchmark import MODELS, qualify
from lab.domain import Outcome, oracle
from lab.fixture import harness
from lab.selectors import cases, fixed, generated
from lab.study import PACKAGED, measure, publish, verify


def test_controls_and_distinctness():
    rows = qualify()
    assert len(rows) == len({r["signature"] for r in rows}) == 18
    assert all(r["changed"] > 0 and r["domain"] == 3456 for r in rows)


def test_seed_replay():
    assert generated(2) == generated(2)
    assert generated(1) != generated(2)


@given(cases())
@settings(max_examples=25, deadline=None, database=None)
def test_http_property(case):
    with harness() as execute:
        assert execute(case)["match"]


def test_prefix_boundary():
    seq = list(fixed())

    def as_row(item):
        c = item[1]
        rule, expected = oracle(c)
        return c, rule["id"], expected

    for position in (36, 37):
        tape = [as_row(seq[1])] * 96
        tape[position - 1] = as_row(seq[0])
        log = []
        a, b = measure(tape, "generated", 4, MODELS[0], log)
        assert a["first"] == len(log) == position
        assert b["hit"] == int(position == 36) and b["checks"] == 36


def test_no_publish_on_interrupt(tmp_path):
    (tmp_path / "latest").write_text("previous")

    def fail(work):
        (work / "partial").touch()
        raise RuntimeError("Cancelled")

    with pytest.raises(RuntimeError):
        publish(fail, tmp_path)
    assert (tmp_path / "latest").read_text() == "previous"
    assert len(list(tmp_path.iterdir())) == 1


def test_preservation_and_difference():
    first = list(fixed())[0][1]
    assert oracle(first)[1] == Outcome(200, True, "unchanged")
    checks = []
    row = measure([(first, "R06", oracle(first)[1])], "fixed", "-", MODELS[0], checks)
    assert row[0]["first"] == 1 and checks[0]["different"] == 1


def test_release_integrity():
    s = verify(PACKAGED)
    assert s["http"]["disagreements"] == 0
    assert s["http"]["total"] == 1956
