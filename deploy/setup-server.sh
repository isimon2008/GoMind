#!/bin/bash
# One-time setup of an Oracle Cloud Ubuntu 24.04 ARM server for GoMind.
# Run on the server as the ubuntu user: bash ~/gomind/deploy/setup-server.sh <hostname>
# It installs Python, Caddy (HTTPS), builds KataGo, and starts GoMind as a service.
set -euo pipefail
HOST="$1"
APP="$HOME/gomind"
KATAGO_VERSION="v1.16.4"

sudo apt-get update
sudo apt-get install -y python3-venv python3-pip build-essential cmake git libzip-dev zlib1g-dev libeigen3-dev caddy

# Oracle's Ubuntu image blocks incoming web traffic in its own firewall; allow HTTP and HTTPS.
for port in 80 443; do
  sudo iptables -C INPUT -p tcp --dport "$port" -j ACCEPT 2>/dev/null \
    || sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport "$port" -j ACCEPT
done
sudo netfilter-persistent save

# KataGo has no ready-made ARM Linux download, so build it (CPU / Eigen backend, about 10 minutes).
if [ ! -x "$APP/.katago-env/bin/katago" ]; then
  rm -rf /tmp/KataGo
  git clone --depth 1 --branch "$KATAGO_VERSION" https://github.com/lightvector/KataGo.git /tmp/KataGo
  (cd /tmp/KataGo/cpp && cmake . -DUSE_BACKEND=EIGEN -DCMAKE_BUILD_TYPE=Release && make -j"$(nproc)")
  mkdir -p "$APP/.katago-env/bin"
  cp /tmp/KataGo/cpp/katago "$APP/.katago-env/bin/katago"
fi
"$APP/.katago-env/bin/katago" version

python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"
mkdir -p "$APP/instance" "$APP/katago-logs"

sudo tee /etc/systemd/system/gomind.service >/dev/null <<UNIT
[Unit]
Description=GoMind
After=network.target

[Service]
User=$USER
WorkingDirectory=$APP
Environment=GOMIND_SECURE_COOKIES=1
ExecStart=$APP/.venv/bin/uvicorn gomind.main:app --host 127.0.0.1 --port 8000 --proxy-headers
Restart=always

[Install]
WantedBy=multi-user.target
UNIT

sudo tee /etc/caddy/Caddyfile >/dev/null <<CADDY
$HOST {
  reverse_proxy 127.0.0.1:8000
}
CADDY

sudo systemctl daemon-reload
sudo systemctl enable --now gomind
sudo systemctl restart gomind caddy
echo "GoMind is running at https://$HOST"
