#!/usr/bin/env bash
# A local-only Herdr App profile. Use a separate OS account for untrusted mods.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
lab="${PLANEO_LAB_HOME:-$HOME/.local/share/planeo-factory-lab}"
[[ "$lab" == /* && ! -L "$lab" ]] || exit 2
work="$lab/desktop"
app="$work/.config/herdr-app"
py="$(command -v python3)"
mkdir -p "$work/.config" "$work/.local/state" "$work/run"
if [[ "${1:-}" == init ]]; then
    shift
    exec "$py" -B planeo/install.py --home "$app" "$@"
fi
[[ -f "$app/planeo-lab.json" ]] || { echo "Run bash planeo/desktop.sh init first." >&2; exit 2; }
clean() {
    env -i HOME="$work" PATH="$PATH" SHELL=/bin/bash LANG="${LANG:-en_US.UTF-8}" \
      DISPLAY="${DISPLAY:-}" XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}" \
      XDG_RUNTIME_DIR="$work/run" XDG_STATE_HOME="$work/.local/state" \
      HC_SESSION=pf-desktop HERDR_APP_HOME="$app" HERDR_APP_NO_UPDATE=1 \
      CODEX_HOME="$work/.codex" CLAUDE_CONFIG_DIR="$work/.claude" "$@"
}
case "${1:-open}" in
 open) cd "$work"; clean herdr-app ;;
 crew) clean "$py" -B "$PWD/planeo/terminals.py" --provision ;;
 plan) clean "$py" -B "$PWD/planeo/terminals.py" --plan ;;
 codexy) clean herdr-app do layout.switch --name codexy-herdr ;;
 factory) clean herdr-app do layout.switch --name planeo-factory ;;
 check) clean herdr-app check "$app/mods/planeo-factory" ;;
 status) clean herdr-app status ;;
 *) echo "Use init, open, crew, check, status, plan, codexy or factory." >&2; exit 2 ;;
esac
