#!/usr/bin/env bash
set -euo pipefail

ROOT='/mnt/DATA/Documents/Operation management software project'
BACKEND="$ROOT/07_Implementation/Backend"
WEB="$ROOT/07_Implementation/Web_Client"

if ! pg_isready -h /mnt/DATA/CampOpsDev/socket -p 5433 >/dev/null 2>&1; then
  echo 'CampOps development database is not running.' >&2
  exit 1
fi

if ! curl -fsS --max-time 2 http://127.0.0.1:8000/health/database >/dev/null 2>&1; then
  nohup "$BACKEND/.venv/bin/uvicorn" app.main:app --app-dir "$BACKEND" --host 127.0.0.1 --port 8000 >> /tmp/campops-backend.log 2>&1 </dev/null &
  for _ in {1..20}; do
    if curl -fsS --max-time 2 http://127.0.0.1:8000/health/database >/dev/null 2>&1; then break; fi
    sleep 1
  done
fi

if ! curl -fsS --max-time 2 http://127.0.0.1:8000/health/database >/dev/null 2>&1; then
  echo 'Backend did not become ready. Check /tmp/campops-backend.log' >&2
  exit 1
fi

if ! curl -fsS --max-time 2 http://127.0.0.1:5173/ >/dev/null 2>&1; then
  nohup npm --prefix "$WEB" run dev -- --host 127.0.0.1 >> /tmp/campops-frontend.log 2>&1 </dev/null &
  for _ in {1..15}; do
    if curl -fsS --max-time 2 http://127.0.0.1:5173/ >/dev/null 2>&1; then break; fi
    sleep 1
  done
fi

if ! curl -fsS --max-time 2 http://127.0.0.1:5173/ >/dev/null 2>&1; then
  echo 'Web client did not become ready. Check /tmp/campops-frontend.log' >&2
  exit 1
fi

echo 'CampOps is ready: http://127.0.0.1:5173/'
echo 'Backend health: http://127.0.0.1:8000/health/database'
