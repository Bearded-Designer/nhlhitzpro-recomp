#!/bin/bash
set -eu
cd "$(dirname "$0")"
for py in python3.12 python3.11 python3; do
 if command -v "$py" >/dev/null 2>&1; then
    exec "$py" install.py "$@"
 fi
done
echo "Install Python 3.12 from python.org, then rerun setup."
exit 1
