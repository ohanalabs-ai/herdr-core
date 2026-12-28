#!/usr/bin/env bash
# Run a single synthetic desk on loopback. Keep state, keys and wheels outside Git.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
lab="${PLANEO_LAB_HOME:-$HOME/.local/share/planeo-factory-lab}"
[[ "$lab" == /* && ! -L "$lab" ]] || { echo "Choose a private absolute lab directory." >&2; exit 2; }
mkdir -p "$lab"
if [[ ! -x "$lab/venv/bin/python" ]]; then python3 -m venv "$lab/venv"; fi
py="$lab/venv/bin/python"
if ! "$py" -I -c 'from importlib.metadata import version; import sys; sys.exit(version("ag-ui-protocol")!="1.0.0" or version("cryptography")!="50.0.0")' 2>/dev/null; then
    "$py" -I -m pip install --only-binary=:all: -r planeo/requirements.txt
fi
unset PYTHONPATH PYTHONHOME
exec "$py" -B -m planeo.server --home "$lab/state"
