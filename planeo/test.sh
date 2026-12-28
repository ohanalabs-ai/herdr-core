#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s planeo/tests -v
python3 -m unittest planeo.security.test_pipeline -v
(cd planeo/connectors && python3 -m unittest discover -s . -v)
(cd planeo/catalog && python3 -m unittest discover -s . -v)
folder="$(mktemp -d)"
python3 planeo/catalog/inventory.py --build planeo/catalog/snapshots --output "$folder"
cmp "$folder/gallery.json" planeo/catalog/gallery.json
cmp "$folder/inventory.csv" planeo/catalog/inventory.csv
python3 planeo/install.py --home "$folder/profile"
test -f "$folder/profile/mods/planeo-factory/main.js"
echo "PASS   catalog exports, profile installer and local tests"
if [[ "${1:-}" == browser ]]; then
    python3 -m planeo.tests.browser "${2:-$folder/screens}"
    echo "Screenshots in ${2:-$folder/screens}"
fi
