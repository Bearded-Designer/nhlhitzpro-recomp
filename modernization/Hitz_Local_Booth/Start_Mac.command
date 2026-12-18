#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    echo "Run Setup_Mac.command first."
    exit 1
fi
exec .venv/bin/python booth.py "$@"
