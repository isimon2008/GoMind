#!/bin/zsh
# Copies GoMind from this Mac to the Oracle server and restarts it.
# Usage: deploy/push.sh <server-ip>          (first time: deploy/push.sh <server-ip> --setup)
# Accounts on the server (instance/) are never overwritten.
set -euo pipefail
cd "${0:A:h}/.."
IP="$1"
HOST="${IP//./-}.sslip.io"
SERVER="ubuntu@$IP"
SSH=(ssh -i ~/.ssh/gomind_oracle -o StrictHostKeyChecking=accept-new)

rsync -az --delete -e "${SSH[*]}" \
  --exclude .git --exclude .venv --exclude .katago-env --exclude instance --exclude katago-logs \
  --exclude tools --exclude .claude --exclude ai-logs --exclude __pycache__ --exclude .DS_Store \
  ./ "$SERVER:gomind/"

if [[ "${2:-}" == "--setup" ]]; then
  "${SSH[@]}" "$SERVER" "bash ~/gomind/deploy/setup-server.sh $HOST"
else
  "${SSH[@]}" "$SERVER" "sudo systemctl restart gomind"
fi
echo "Open https://$HOST"
