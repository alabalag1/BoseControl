#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
exec python/.venv/bin/python -B desktop/parallels.py "$@"
