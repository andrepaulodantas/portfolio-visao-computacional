#!/usr/bin/env bash
# Sobe a API (porta 8000) e a interface (porta 3000).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/backend/.venv"

if [[ ! -x "$VENV/bin/uvicorn" ]]; then
  echo "Ambiente Python ausente em backend/.venv."
  echo "Python environment missing at backend/.venv."
  echo "Veja o README: python3 -m venv backend/.venv && pip install -r backend/requirements.txt -r backend/requirements-ml.txt"
  exit 1
fi

if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "Dependências do frontend ausentes."
  echo "Frontend dependencies missing."
  echo "Veja o README: npm ci --prefix frontend"
  exit 1
fi

export NEXT_TELEMETRY_DISABLED=1
export DETECTOR="${DETECTOR:-auto}"
export YOLO_MODEL="${YOLO_MODEL:-yolo26n.pt}"
export YOLO_DEVICE="${YOLO_DEVICE:-cpu}"
export YOLO_ALLOW_DOWNLOAD="${YOLO_ALLOW_DOWNLOAD:-1}"
export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://127.0.0.1:8000}"

PIDS=()

cleanup() {
  local pid
  for pid in "${PIDS[@]}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

"$VENV/bin/uvicorn" app.main:app --app-dir "$ROOT/backend" --host 127.0.0.1 --port 8000 &
PIDS+=("$!")

(
  cd "$ROOT/frontend"
  npm run dev -- --hostname 127.0.0.1 --port 3000
) &
PIDS+=("$!")

echo "API  http://127.0.0.1:8000/docs"
echo "Web  http://127.0.0.1:3000"
echo "DETECTOR=$DETECTOR  YOLO_MODEL=$YOLO_MODEL  YOLO_DEVICE=$YOLO_DEVICE"

wait -n "${PIDS[@]}"
cleanup
