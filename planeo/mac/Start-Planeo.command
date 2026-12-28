#!/bin/bash
set -euo pipefail
umask 077
here="$(cd "$(dirname "$0")" && pwd -P)"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
for name in python3.12 python3.13 python3.14 python3.11 python3; do
    if command -v "$name" >/dev/null && "$name" -I -c 'import sys, sqlite3, venv; sys.exit(sys.version_info < (3,11))' 2>/dev/null; then
        exec /usr/bin/env -i HOME="$HOME" PATH="$PATH" LANG="en_US.UTF-8" SHELL=/bin/bash \
            "$(command -v "$name")" -I -B -u "$here/rehearsal.py" "$@"
    fi
done
echo 'Install Python 3.12 with SQLite and venv, then run again. Homebrew users can use brew install python@3.12.' >&2
exit 2
