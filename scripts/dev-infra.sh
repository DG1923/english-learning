#!/bin/sh
# Bring up WSL-side voice infra for `make dev`: LiveKit SFU + Ollama LLM.
# Usage (from repo root on Windows):  make dev-infra
#   $1 = WSL path of the Windows repo checkout (e.g. /mnt/e/idea/english-learning)
set -eu

WIN_REPO="${1:?usage: dev-infra.sh <wsl-path-of-windows-repo>}"
WSL_DIR="${WSL_PROJECT_DIR:-/home/giap/eng/english-learning}"

mkdir -p "$WSL_DIR/deploy"
for f in docker-compose.yml deploy/livekit.yaml deploy/.env.example; do
  cp "$WIN_REPO/$f" "$WSL_DIR/$f"
done
cd "$WSL_DIR"
if [ ! -f .env.docker ]; then
  cp deploy/.env.example .env.docker
  echo "created .env.docker from example (replace keys for production)"
fi

# The WSL VM IP changes after `wsl --shutdown`; always pass it fresh.
# (Shell env wins over .env.docker; the file value is only a fallback.)
LIVEKIT_NODE_IP="$(hostname -I | awk '{print $1}')"
export LIVEKIT_NODE_IP
echo "LIVEKIT_NODE_IP=$LIVEKIT_NODE_IP"

docker compose --env-file .env.docker up -d livekit ollama
sleep 8
docker compose --env-file .env.docker ps --format 'table {{.Name}}\t{{.Status}}'
echo "--- livekit ---"
curl -s -o /dev/null -w 'http:%{http_code}\n' http://127.0.0.1:7880/
echo "--- ollama models ---"
docker compose --env-file .env.docker exec -T ollama ollama list 2>&1 | head -5
