"""Read the study independently of the dashboard and compare against a repeat run."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path


def audit(folder):
    def load(name):
        with (folder / name).open(encoding="utf-8") as f:
            return list(csv.DictReader(f))

    summary = json.loads((folder / "summary.json").read_text())
    print("Study", summary["run_id"])
    with (folder / "http.jsonl").open(encoding="utf-8") as f:
        http = [json.loads(row) for row in f]
    print(
        "HTTP",
        len(http),
        "| Unique inputs",
        len({r["key"] for r in http}),
        "| Differences",
        sum(r["actual"] != r["expected"] for r in http),
    )
    print(
        "Responses",
        "   ".join(
            f"{s} = {n}"
            for s, n in sorted(Counter(r["actual"]["status"] for r in http).items())
        ),
    )
    rows = load("runs.csv")
    for budget in ["fixed", "native", "equal"]:
        part = [r for r in rows if r["budget"] == budget]
        hits = [r for r in part if r["hit"] == "1"]
        unique = {r["model"] for r in hits}
        work = sum(int(r["checks"]) for r in part)
        print(
            f"{budget:<8} {len(unique):2}/18 models    {len(hits):3}/{len(part):3} trials    {work:6,} checks"
        )
        recorded = summary["budgets"][budget]
        if (len(hits), len(unique), work) != (
            recorded["hits"],
            recorded["distinct"],
            recorded["checks"],
        ):
            raise SystemExit("Totals differ")
    return (
        [(r["key"], r["actual"]) for r in http],
        [(r["budget"], r["seed"], r["model"], r["first"], r["checks"]) for r in rows],
    )


if __name__ == "__main__":
    first = audit(Path("evidence"))
    if "--repeat" in sys.argv:
        other = Path("runs") / Path("runs/latest").read_text().strip()
        print()
        if (
            other.joinpath("summary.json").read_bytes()
            == Path("evidence/summary.json").read_bytes()
        ):
            raise SystemExit("Run a fresh study before using --repeat.")
        if audit(other) != first:
            raise SystemExit(
                "Repeat differs. Inspect the recorded environment and inputs."
            )
        print("\nPASS   Ordered inputs, HTTP outcomes and trial results agree.")
