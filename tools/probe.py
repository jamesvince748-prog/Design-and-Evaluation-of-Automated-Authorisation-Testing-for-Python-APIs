"""Print live results for four synthetic checks on this lab's loopback port."""

import json
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8765/api/"


def local(path, payload=None):
    body = json.dumps(payload).encode() if payload else None
    req = Request(BASE + path, data=body, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        return json.load(response)


if __name__ == "__main__":
    print("GET /api/health  ", local("health"))
    examples = local("protocol")["cases"]
    for n in (11, 12, 16, 15):
        c = examples[n - 1]
        result = local("check", c["input"])
        print(
            f"\n{n:02}  {result['method']:<6} {result['path']:<28} {result['rule']}  {result['actual']['status']}"
        )
        before, after = result["before"], result["after"]
        end = "absent" if after is None else "v" + str(after["version"])
        print(
            f"    SQLite v{before['version']} -> {end:<7}  {result['actual']['effect']:<12}  match = {result['match']}"
        )
        if not result["match"] or result["actual"]["status"] != c["expected"]:
            raise SystemExit("Unexpected observation")
