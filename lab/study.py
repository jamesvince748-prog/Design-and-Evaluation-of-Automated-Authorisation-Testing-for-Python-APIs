"""Generate once per seed, then compare the same ordered records under two budgets."""

import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import sqlite3
import statistics
import tempfile
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .benchmark import MODELS, offline, qualify
from .domain import PROTOCOL, ROOT, Outcome
from .fixture import harness
from .selectors import EQUAL, NATIVE, SEEDS, fixed, generated

PACKAGED = ROOT / "evidence"
RUNS = ROOT / "runs"
FILES = (
    "summary.json",
    "validation.csv",
    "runs.csv",
    "checks.csv",
    "http.jsonl",
    "report.html",
    "manifest.json",
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    files = list(PROTOCOL.glob("*.*")) + [ROOT / "requirements-lock.txt"]
    files += [
        ROOT / "lab" / (n + ".py")
        for n in ("domain", "fixture", "service", "selectors", "benchmark", "study")
    ]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(files)}


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def latest():
    marker = RUNS / "latest"
    return RUNS / marker.read_text().strip() if marker.exists() else PACKAGED


def publish(action, root=RUNS):
    """Expose complete immutable directories only, replacing the current pointer last."""
    root.mkdir(exist_ok=True, parents=True)
    work = Path(tempfile.mkdtemp(dir=root, prefix=".pending-"))
    try:
        summary = action(work)
        name = summary["run_id"]
        work.rename(root / name)
        marker = root / (".pointer-" + name)
        marker.write_text(name, encoding="ascii")
        os.replace(marker, root / "latest")
        return summary
    finally:
        if work.exists():
            shutil.rmtree(work)


def measure(seq, suite, seed, model, checks):
    first = None
    elapsed = 0
    prefix_time = None
    for index, (case, rule, base) in enumerate(seq, 1):
        t = time.perf_counter_ns()
        result = offline(case, base, model)
        different = result != base
        elapsed += time.perf_counter_ns() - t
        checks.append(
            dict(
                suite=suite,
                seed=seed,
                model=model["id"],
                index=index,
                case=case.key(),
                rule=rule,
                expected=base.compact(),
                observed=result.compact(),
                different=int(different),
            )
        )
        if index == EQUAL:
            prefix_time = elapsed
        if different:
            first = index
            break
    rows = []
    for label, cap in (
        [("fixed", EQUAL)]
        if suite == "fixed"
        else [("native", NATIVE), ("equal", EQUAL)]
    ):
        hit = first is not None and first <= cap
        work = first if hit else cap
        cost = prefix_time if label == "equal" and not hit else elapsed
        rows.append(
            dict(
                budget=label,
                seed=seed,
                model=model["id"],
                hit=int(hit),
                first=first if hit else "",
                checks=work,
                evaluation_us=round(cost / 1000, 3),
                stop="difference" if hit else "limit",
            )
        )
    return rows


def aggregate(trials, valid):
    budgets = {}
    for name in ("fixed", "native", "equal"):
        part = [t for t in trials if t["budget"] == name]
        hits = [t for t in part if t["hit"]]
        freq = Counter(t["model"] for t in hits)
        counts = [
            sum(t["seed"] == seed for t in hits)
            for seed in (SEEDS if name != "fixed" else ["-"])
        ]
        budgets[name] = dict(
            distinct=len(freq),
            hits=len(hits),
            attempts=len(part),
            checks=sum(t["checks"] for t in part),
            median_first=statistics.median([t["first"] for t in hits])
            if hits
            else None,
            median_us=statistics.median([t["evaluation_us"] for t in hits])
            if hits
            else None,
            by_seed=counts,
            median=statistics.median(counts),
            by_model={v["id"]: freq[v["id"]] for v in valid},
        )
    return budgets


def offline_page(s):
    import html

    b = s["budgets"]
    title = "Authorisation Lab"
    h = [
        '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Shane | Authorisation Lab</title><style>body{font:16px/1.55 system-ui;color:#182040;background:#f4f6ff;margin:4% auto;padding:0 4%;max-width:940px}header{background:#252254;color:white;padding:24px 32px;border-radius:20px}small{color:#6654db}h1,h2{margin:10px 0}table{width:100%;background:white;border-collapse:collapse}th,td{text-align:left;padding:9px;border-bottom:1px solid #e0e4f3}th{background:#e8e7ff}div{overflow:auto}p{margin:12px 0}section{margin:28px 0}td.h{color:#027864;font-weight:bold}td.z{color:#a94716}header p{overflow-wrap:anywhere}@media print{body{margin:0;font-size:11px}tr{break-inside:avoid}}</style>",
        f"<header>SHANE &nbsp; / &nbsp; STUDY RECORD<h1>{title}</h1><p>{s['run_id']}</p>{s['http']['total']:,} HTTP checks · {s['http']['disagreements']} disagreements · {len(s['models'])} offline models</header>",
        "<section><h2>Detection and work</h2><div><table><tr><th>Sequence</th><th>Models</th><th>Trials hit</th><th>Checks</th><th>Median first hit</th></tr>",
    ]
    for label, name in [
        ("Fixed · 36", "fixed"),
        ("Generated · 96", "native"),
        ("Generated · first 36", "equal"),
    ]:
        x = b[name]
        h.append(
            f"<tr><td>{label}</td><td>{x['distinct']}/18</td><td>{x['hits']}/{x['attempts']}</td><td>{x['checks']:,}</td><td>{x['median_first']}</td></tr>"
        )
    h.append(
        "</table></div><p>Each shorter sequence uses the same seed and stops at check 36. Do not add the two generated rows. A hit is a changed offline observation.</p></section><h2>Individual models</h2><div><table><tr><th>Model</th><th>Observed change</th><th>Fixed</th><th>96 × 20</th><th>36 × 20</th></tr>"
    )
    for v in s["models"]:
        i = v["id"]
        h.append(f"<tr><td>{i}</td><td>{html.escape(v['label'])}</td>")
        for label in b:
            n = b[label]["by_model"][i]
            val = ("Yes" if n else "No") if label == "fixed" else f"{n}/20"
            h.append('<td class="' + ("h" if n else "z") + '">' + val + "</td>")
        h.append("</tr>")
    h.append(
        "</table></div><h2>Seed totals</h2><p>Models detected in seed order, 1 to 20.</p>"
    )
    for name in ("native", "equal"):
        h.append(
            f"<p><b>{name.title()}</b> &nbsp; "
            + " · ".join(map(str, b[name]["by_seed"]))
            + "</p>"
        )
    return (
        "".join(h)
        + "<p>Source files &nbsp; summary.json, runs.csv, checks.csv, http.jsonl and validation.csv.</p></html>"
    )


def run(out, progress=print):
    started = time.perf_counter()
    run_id = (
        datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ-")
        + uuid.uuid4().hex[:6]
    )
    progress(f"01  {run_id}  |  Checking policy and controls")
    valid = qualify()
    progress("02  3,456 policy decisions agree  |  18 distinct changes validated")
    named = list(fixed())
    streams = {"-": [c for _, c, _ in named]}
    for seed in SEEDS:
        streams[seed] = generated(seed)
    progress("03  Frozen sequences ready  |  36 fixed + 20 x 96 generated")
    refs = []
    offline_streams = {}
    with harness() as execute, (out / "http.jsonl").open("w", encoding="utf-8") as log:
        for key, cases in streams.items():
            buf = []
            for j, c in enumerate(cases, 1):
                res = execute(c)
                res.update(
                    seed=key,
                    index=j,
                    key=c.key(),
                    name=named[j - 1][0] if key == "-" else f"Seed {key} / {j}",
                )
                log.write(json.dumps(res, separators=(",", ":")) + "\n")
                refs.append(res)
                buf.append((c, res["rule"], Outcome(**res["expected"])))
            offline_streams[key] = buf
            if key in ("-", 5, 10, 15, 20):
                progress(
                    f"04  HTTP and SQLite  |  {len(refs):,} / 1,956 reference checks"
                )
    http = dict(
        total=len(refs),
        disagreements=sum(not r["match"] for r in refs),
        distinct=len({r["key"] for r in refs}),
        statuses=dict(Counter(str(r["actual"]["status"]) for r in refs)),
    )
    for name, fixed_suite in [("fixed", True), ("generated", False)]:
        records = [r for r in refs if (r["seed"] == "-") == fixed_suite]
        http[name] = dict(
            count=len(records),
            distinct=len({r["key"] for r in records}),
            rules=dict(sorted(Counter(r["rule"] for r in records).items())),
        )
    progress(
        f"05  {http['disagreements']} HTTP disagreements  |  Scoring offline models"
    )
    trials, checks = [], []
    for key, seq in offline_streams.items():
        for model in MODELS:
            trials.extend(
                measure(seq, "fixed" if key == "-" else "generated", key, model, checks)
            )
    budgets = aggregate(trials, valid)
    for label, b in budgets.items():
        progress(
            f"    {label:9}  {b['distinct']:2}/18 models   {b['hits']:3}/{b['attempts']} trials   {b['checks']:,} checks"
        )
    summary = dict(
        run_id=run_id,
        seeds=list(SEEDS),
        allowances={"fixed": EQUAL, "native": NATIVE, "equal": EQUAL},
        environment={
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
            "os": platform.system(),
            "architecture": platform.machine(),
            **{
                n: importlib.metadata.version(n)
                for n in [
                    "fastapi",
                    "starlette",
                    "uvicorn",
                    "httpx2",
                    "pytest",
                    "hypothesis",
                    "pydantic",
                ]
            },
        },
        inputs=inputs(),
        models=valid,
        http=http,
        budgets=budgets,
        comparison_seconds=round(time.perf_counter() - started, 3),
    )
    write_csv(out / "validation.csv", valid)
    write_csv(out / "runs.csv", trials)
    write_csv(out / "checks.csv", checks)
    dump(out / "summary.json", summary)
    (out / "report.html").write_text(offline_page(summary), encoding="utf-8")
    dump(
        out / "manifest.json", {n: sha(out / n) for n in FILES if n != "manifest.json"}
    )
    verify(out)
    progress(
        f"06  Verified evidence  |  {len(checks):,} offline rows  |  {len(trials)} trial summaries"
    )
    return summary


def verify(folder):
    def require(ok, detail):
        if not ok:
            raise ValueError("Evidence verification failed: " + detail)

    manifest = read_json(folder / "manifest.json")
    require(set(manifest) == set(FILES) - {"manifest.json"}, "file list")
    for name, digest in manifest.items():
        require(sha(folder / name) == digest, name)
    s = read_json(folder / "summary.json")
    require(inputs() == s["inputs"], "source versions")
    with (folder / "http.jsonl").open(encoding="utf-8") as f:
        refs = [json.loads(line) for line in f]
    require(
        len(refs) == s["http"]["total"] == EQUAL + NATIVE * len(SEEDS), "HTTP total"
    )
    require(
        sum(r["expected"] != r["actual"] for r in refs) == s["http"]["disagreements"],
        "agreement",
    )
    with (folder / "runs.csv").open(encoding="utf-8") as f:
        trials = list(csv.DictReader(f))
    with (folder / "checks.csv").open(encoding="utf-8") as f:
        groups = {}
        for r in csv.DictReader(f):
            seq = groups.setdefault((r["seed"], r["model"]), [])
            require(
                int(r["index"]) == len(seq) + 1 and (not seq or not seq[-1]), "ordering"
            )
            seq.append(r["expected"] != r["observed"])
    require(len(groups) == 378 and len(trials) == 738, "denominators")
    for t in trials:
        seq = groups[t["seed"], t["model"]][: s["allowances"][t["budget"]]]
        require(
            int(t["checks"]) == len(seq) and int(t["hit"]) == int(seq[-1]),
            "prefix consistency",
        )
        require(t["first"] == (str(len(seq)) if seq[-1] else ""), "first difference")
        for field in ("checks", "hit", "first", "seed"):
            if t[field] not in ("-", ""):
                t[field] = int(t[field])
        t["evaluation_us"] = float(t["evaluation_us"])
    require(aggregate(trials, s["models"]) == s["budgets"], "budget totals")
    return s


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        type=Path,
        metavar="FOLDER",
        help="Audit an existing evidence folder",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Check the policy domain and offline controls",
    )
    args = parser.parse_args()
    if args.validate:
        models = qualify()
        print("3,456 / 3,456 policy decisions agree  |  36 fixed expectations agree")
        print("Model    Family                    Changed cases     Control")
        for m in models:
            print(f"{m['id']:<9}{m['family']:<26}{m['changed']:>4} / 3,456       pass")
        print("18 non-empty, distinct signatures. All controls passed.")
    else:
        s = verify(args.verify) if args.verify else publish(run)
        print("Verified:", s["run_id"], "|", args.verify or ("runs/" + s["run_id"]))
        if s["http"]["disagreements"]:
            raise SystemExit("HTTP disagreement recorded")
