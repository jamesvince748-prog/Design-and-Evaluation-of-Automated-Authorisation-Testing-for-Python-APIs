#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    if command -v python3.12 >/dev/null; then python3.12 -m venv .venv
    else python3 -m venv .venv
    fi
fi
if [ ! -f .venv/ready-v1 ]; then
    .venv/bin/python -m pip install --disable-pip-version-check -r requirements-lock.txt
    .venv/bin/python -m pip check
    touch .venv/ready-v1
fi
exec .venv/bin/python -m lab --open
