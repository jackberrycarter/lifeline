#!/usr/bin/env bash
# Lifeline — Easy Linux & macOS Installer & Updater
# One-liner (install or update):
#   curl -fsSL https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install.sh | bash
# Or from a downloaded copy:
#   ./install.sh
# Re-running on an existing install automatically updates hands-free without
# touching your health database, photos, or settings.

set -euo pipefail

REPO_ZIP="${LIFELINE_ARCHIVE_URL:-https://github.com/jackberrycarter/lifeline/archive/refs/heads/main.zip}"
PORT="${LIFELINE_PORT:-8420}"
INSTALL_ROOT="${LIFELINE_DIR:-$HOME/.local/share/lifeline}"
APP_DIR="$INSTALL_ROOT/app"
STATIC_DIR="$APP_DIR/static"
DATA_DIR="$INSTALL_ROOT/data"
CONFIG_ENV="$INSTALL_ROOT/config.env"
UPDATE_FLAG=0

for arg in "$@"; do
  case "$arg" in
    --update|-u) UPDATE_FLAG=1 ;;
  esac
done

say()  { printf "\n\033[1;36m==>\033[0m %s\n" "$*"; }
ok()   { printf "    \033[1;32m[OK]\033[0m %s\n" "$*"; }
warn() { printf "    \033[1;33m[!]\033[0m  %s\n" "$*"; }
err()  { printf "    \033[1;31m[ERR]\033[0m %s\n" "$*" >&2; }

ask() {
  local prompt="$1" default="$2" ans=""
  if [ -r /dev/tty ]; then
    printf "%s " "$prompt" > /dev/tty
    IFS= read -r ans < /dev/tty || true
  fi
  printf "%s" "${ans:-$default}"
}

IS_UPDATE=0
if [ "$UPDATE_FLAG" -eq 1 ] || [ -f "$APP_DIR/server.py" ] || [ -f "$CONFIG_ENV" ]; then
  IS_UPDATE=1
fi

printf "\n==============================================\n"
if [ "$IS_UPDATE" -eq 1 ]; then
  printf "          Lifeline - Easy Updater             \n"
else
  printf "          Lifeline - Easy Installer           \n"
fi
printf "==============================================\n"
printf "Private self-hosted nutrition, fitness & health tracker.\n"
printf "Zero third-party packages — pure Python 3.\n"

say "Checking for Python 3..."
if ! command -v python3 >/dev/null 2>&1; then
  err "Python 3 is required but not installed."
  printf "    Ubuntu/Debian: sudo apt update && sudo apt install -y python3\n"
  printf "    Fedora:        sudo dnf install -y python3\n"
  printf "    macOS:         brew install python3\n"
  exit 1
fi
PY_BIN="$(command -v python3)"
PY_VER="$("$PY_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
ok "Found Python $PY_VER ($PY_BIN)"

BIND_HOST=""
if [ "$IS_UPDATE" -eq 1 ]; then
  if [ -f "$CONFIG_ENV" ]; then
    BIND_HOST="$(sed -n 's/^HOST=//p' "$CONFIG_ENV" | head -n 1 || true)"
  fi
  if [ -z "$BIND_HOST" ] && [ -f "$HOME/.config/systemd/user/lifeline.service" ]; then
    BIND_HOST="$(sed -n 's/^Environment=HOST=//p' "$HOME/.config/systemd/user/lifeline.service" | head -n 1 || true)"
  fi
  BIND_HOST="${BIND_HOST:-${LIFELINE_HOST:-0.0.0.0}}"
  ok "Existing install detected — keeping your network setting ($BIND_HOST) and health data untouched."
elif [ -n "${LIFELINE_HOST:-}" ]; then
  BIND_HOST="$LIFELINE_HOST"
  ok "Using LIFELINE_HOST=$BIND_HOST."
else
  say "Network access preference"
  printf "    Allow other devices (phones, tablets, other PCs) on your home network to open Lifeline?\n"
  LAN_ANS="$(ask "    Allow home network access? [Y/n]:" "Y")"
  if [[ "$LAN_ANS" =~ ^[Nn] ]]; then
    BIND_HOST="127.0.0.1"
  else
    BIND_HOST="0.0.0.0"
  fi
fi

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  CAND="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if [ -f "$CAND/server.py" ] && [ -f "$CAND/static/index.html" ]; then
    SCRIPT_DIR="$CAND"
  fi
fi

TMP_STAGE=""
cleanup() {
  if [ -n "$TMP_STAGE" ] && [ -d "$TMP_STAGE" ]; then
    rm -rf "$TMP_STAGE"
  fi
}
trap cleanup EXIT

SOURCE_DIR="$SCRIPT_DIR"
if [ -z "$SOURCE_DIR" ]; then
  say "Downloading latest Lifeline package from GitHub..."
  TMP_STAGE="$(mktemp -d)"
  ZIP_FILE="$TMP_STAGE/lifeline.zip"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$REPO_ZIP" -o "$ZIP_FILE"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$ZIP_FILE" "$REPO_ZIP"
  else
    "$PY_BIN" -c 'import urllib.request, sys; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])' "$REPO_ZIP" "$ZIP_FILE"
  fi
  SOURCE_DIR="$("$PY_BIN" - "$ZIP_FILE" "$TMP_STAGE/extract" <<'PY'
import os, sys, zipfile
zip_path, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
out_real = os.path.realpath(out_dir)
with zipfile.ZipFile(zip_path, "r") as zf:
    for member in zf.infolist():
        target = os.path.realpath(os.path.join(out_real, member.filename))
        if target != out_real and not target.startswith(out_real + os.sep):
            raise SystemExit("Unsafe path in archive")
        zf.extract(member, out_real)
roots = [os.path.join(out_real, d) for d in os.listdir(out_real) if os.path.isdir(os.path.join(out_real, d))]
if len(roots) == 1 and os.path.isfile(os.path.join(roots[0], "server.py")):
    print(roots[0])
elif os.path.isfile(os.path.join(out_real, "server.py")):
    print(out_real)
else:
    raise SystemExit("Downloaded archive did not contain server.py")
PY
)"
  if [ ! -f "$SOURCE_DIR/server.py" ] || [ ! -f "$SOURCE_DIR/static/index.html" ]; then
    err "Downloaded archive did not contain Lifeline files."
    exit 1
  fi
  ok "Downloaded and verified latest Lifeline package."
fi

say "Installing Lifeline into $INSTALL_ROOT..."
mkdir -p "$APP_DIR" "$STATIC_DIR" "$DATA_DIR"

for top_file in server.py workout_guide.py version.json; do
  if [ -f "$SOURCE_DIR/$top_file" ]; then
    cp "$SOURCE_DIR/$top_file" "$APP_DIR/$top_file"
  fi
done
if [ -d "$SOURCE_DIR/static" ]; then
  cp -R "$SOURCE_DIR/static/." "$STATIC_DIR/"
fi
chmod +x "$APP_DIR/server.py"

cat > "$CONFIG_ENV" <<EOF
HOST=$BIND_HOST
PORT=$PORT
EOF

INSTALLED_VER=""
if [ -f "$APP_DIR/version.json" ]; then
  INSTALLED_VER="$("$PY_BIN" -c 'import json,sys; d=json.load(open(sys.argv[1])); print(f" (v{d[\"version\"]})" if d.get("version") else "")' "$APP_DIR/version.json" 2>/dev/null || true)"
fi
ok "Installed app files${INSTALLED_VER} (existing data in $DATA_DIR is never overwritten)."

cat > "$INSTALL_ROOT/update.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
echo "Updating Lifeline from GitHub (your health data is never touched)..."
if command -v curl >/dev/null 2>&1; then
  curl -fsSL https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install.sh | bash -s -- --update
elif command -v wget >/dev/null 2>&1; then
  wget -qO- https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install.sh | bash -s -- --update
else
  echo "Need curl or wget to update Lifeline." >&2
  exit 1
fi
EOF
chmod +x "$INSTALL_ROOT/update.sh"

cat > "$INSTALL_ROOT/uninstall.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
echo "Stopping and removing Lifeline..."
if command -v systemctl >/dev/null 2>&1; then
  systemctl --user disable --now lifeline.service 2>/dev/null || true
  rm -f "\$HOME/.config/systemd/user/lifeline.service"
  systemctl --user daemon-reload 2>/dev/null || true
fi
if [ -f "$INSTALL_ROOT/lifeline.pid" ]; then
  kill "\$(cat "$INSTALL_ROOT/lifeline.pid")" 2>/dev/null || true
  rm -f "$INSTALL_ROOT/lifeline.pid"
fi
rm -rf "$APP_DIR"
rm -f "$INSTALL_ROOT/update.sh" "$INSTALL_ROOT/config.env"
read -r -p "Also delete your saved health & food data in $DATA_DIR? [y/N]: " ans || true
if [[ "\${ans:-N}" =~ ^[Yy] ]]; then
  rm -rf "$DATA_DIR"
  echo "Health data deleted."
else
  echo "Health data kept safely at: $DATA_DIR"
fi
echo "Lifeline uninstalled."
EOF
chmod +x "$INSTALL_ROOT/uninstall.sh"

if [ "${LIFELINE_SKIP_SYSTEMD:-0}" != "1" ] && command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
  say "Setting up background service (systemd user service — no sudo needed)..."
  UNIT_DIR="$HOME/.config/systemd/user"
  mkdir -p "$UNIT_DIR"
  cat > "$UNIT_DIR/lifeline.service" <<EOF
[Unit]
Description=Lifeline Nutrition, Fitness & Health Tracker
After=network-online.target

[Service]
Type=simple
WorkingDirectory=$APP_DIR
Environment=DATA_DIR=$DATA_DIR
Environment=STATIC_DIR=$STATIC_DIR
Environment=HOST=$BIND_HOST
Environment=PORT=$PORT
Environment=LIFELINE_SYSTEMD=1
ExecStart=$PY_BIN $APP_DIR/server.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable --now lifeline.service
  systemctl --user restart lifeline.service
  if command -v loginctl >/dev/null 2>&1; then
    loginctl enable-linger "$USER" 2>/dev/null || true
  fi
  ok "Background service lifeline.service enabled and running."
else
  say "Starting Lifeline in the background..."
  if [ -f "$INSTALL_ROOT/lifeline.pid" ]; then
    kill "$(cat "$INSTALL_ROOT/lifeline.pid")" 2>/dev/null || true
    sleep 0.3
  fi
  (
    cd "$APP_DIR"
    DATA_DIR="$DATA_DIR" STATIC_DIR="$STATIC_DIR" HOST="$BIND_HOST" PORT="$PORT" \
      nohup "$PY_BIN" "$APP_DIR/server.py" > "$INSTALL_ROOT/lifeline.log" 2>&1 < /dev/null &
    echo $! > "$INSTALL_ROOT/lifeline.pid"
  )
  ok "Started in background (log: $INSTALL_ROOT/lifeline.log)."
fi

say "Verifying Lifeline is responding..."
READY=0
for _ in $(seq 1 25); do
  if "$PY_BIN" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:$PORT/api/ping', timeout=1)" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 0.3
done

if [ "$READY" -ne 1 ]; then
  err "Lifeline did not respond on port $PORT."
  if command -v systemctl >/dev/null 2>&1; then
    systemctl --user status lifeline.service --no-pager || true
  fi
  exit 1
fi

LAN_IP=""
if [ "$BIND_HOST" = "0.0.0.0" ]; then
  LAN_IP="$("$PY_BIN" -c 'import socket; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(("1.1.1.1",80)); print(s.getsockname()[0]); s.close()' 2>/dev/null || true)"
fi

printf "\n==============================================\n"
if [ "$IS_UPDATE" -eq 1 ]; then
  printf "      Lifeline updated and running!%s\n" "$INSTALLED_VER"
else
  printf "         Lifeline is up and running!          \n"
fi
printf "==============================================\n"
printf "  Open on this machine:  http://localhost:%s\n" "$PORT"
if [ -n "$LAN_IP" ]; then
  printf "  Open on home network:  http://%s:%s\n" "$LAN_IP" "$PORT"
fi
printf "  Your health data:      %s\n" "$DATA_DIR"
printf "  Update anytime:        %s/update.sh  (or click 'Updates' in the app)\n" "$INSTALL_ROOT"
printf "  Uninstall anytime:     %s/uninstall.sh\n\n" "$INSTALL_ROOT"
if [ "$IS_UPDATE" -eq 1 ]; then
  printf "Refresh Lifeline in your browser to use the latest version.\n\n"
else
  printf "Open the link above in your browser to run the Welcome Setup Wizard!\n\n"
fi
