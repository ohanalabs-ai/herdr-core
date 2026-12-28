#!/bin/bash
# A separate entry point. Desktop bootstrap never starts or changes Kubernetes.
set -euo pipefail
umask 077
mode="${1:-mcp}"
lab="$HOME/.pf269c1"
root="$lab/Planeo-Herdr-Factory"
case "$mode" in
    mcp|render|up|status|ui) ;;
    *) echo 'Use mcp, render, up, status, or ui.' >&2; exit 2 ;;
esac
[[ -x "$lab/venv/bin/python" && -d "$root/planeo/connectors" && ! -L "$lab" ]] || {
    echo 'Run Start-Planeo.command --test or launch the desktop first.' >&2; exit 2
}
cd "$(dirname "$0")"
"$lab/venv/bin/python" -IB -c 'import sys; sys.path.insert(0, sys.argv[1]); import rehearsal as r; r.unpack(r.archives())' "$PWD"
cd "$root/planeo/connectors"
export PLANEO_CONNECTOR_STATE="$lab/connectors"
mkdir -p "$PLANEO_CONNECTOR_STATE"
[[ ! -L "$PLANEO_CONNECTOR_STATE" ]] || exit 2
envdir="$PLANEO_CONNECTOR_STATE/venv"
if [[ "$mode" == mcp || "$mode" == render || "$mode" == up ]]; then
    if [[ ! -x "$envdir/bin/python" ]]; then
        "$lab/venv/bin/python" -I -m venv "$envdir"
    fi
    "$envdir/bin/python" -I -m pip install --disable-pip-version-check --only-binary=:all: \
        mcp==1.29.0 PyYAML==6.0.3 jsonschema==4.26.0
fi
export PATH="$envdir/bin:$lab/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
unset PYTHONHOME PYTHONPATH PLANEO_CHART_CACHE
if [[ "$mode" == mcp ]]; then
    exec env -i HOME="$PLANEO_CONNECTOR_STATE" PATH="$PATH" LANG=en_US.UTF-8 "$envdir/bin/python" -B sdk_probe.py
fi
if [[ "$mode" == render || "$mode" == up ]]; then
    for tool in kagent helm shasum; do
        command -v "$tool" >/dev/null || { echo "Missing $tool. See README.md for versions." >&2; exit 2; }
    done
fi
if [[ "$mode" != render ]]; then
    for tool in docker kubectl kind; do
        command -v "$tool" >/dev/null || { echo "Missing $tool. See README.md for versions." >&2; exit 2; }
    done
fi
exec bash kind.sh "$mode"
