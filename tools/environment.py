"""Check the packages required for a repeatable study."""

import platform
import sqlite3
from importlib.metadata import version
from pathlib import Path

if __name__ == "__main__":
    print(
        "Python",
        platform.python_version(),
        "|",
        platform.system(),
        platform.machine(),
        "| SQLite",
        sqlite3.sqlite_version,
    )
    root = Path(__file__).resolve().parents[1]
    for line in (root / "requirements.txt").read_text().splitlines():
        name, target = line.split("==")
        actual = version(name)
        print(
            f"{name:<14} {actual:<14}",
            "OK" if actual == target else f"Expected {target}",
        )
        if actual != target:
            raise SystemExit(
                "Install requirements-lock.txt before repeating the study."
            )
