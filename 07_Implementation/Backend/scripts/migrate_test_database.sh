#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"
cd "$BACKEND_DIR"

if [[ ! -f .env.test ]]; then
    echo "ERROR: Backend/.env.test is missing. No migration was run."
    exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
    echo "ERROR: Backend virtual environment is missing. No migration was run."
    exit 1
fi

set -a
source .env.test
set +a
export APP_ENV=development
export PYTHONPATH="$BACKEND_DIR${PYTHONPATH:+:$PYTHONPATH}"

required=(
    "CAMP_OPS_TEST_MODE=1"
    "APP_ENV=development"
    "DB_NAME=camp_operations_test"
    "DB_USER=campops_test"
    "DB_HOST=127.0.0.1"
    "DB_PORT=5433"
)
for item in "${required[@]}"; do
    key="${item%%=*}"
    expected="${item#*=}"
    actual="$(printenv "$key" || true)"
    if [[ "$actual" != "$expected" ]]; then
        echo "DATABASE SAFETY CHECK FAILED: $key must be '$expected'."
        echo "No migration was run."
        exit 1
    fi
done

.venv/bin/python - <<'PY'
from sqlalchemy import text
from app.database import engine

if engine.url.database != "camp_operations_test" or engine.url.username != "campops_test":
    raise SystemExit("DATABASE SAFETY CHECK FAILED: application engine target mismatch.")

with engine.connect() as connection:
    database, user, port, host = connection.execute(text("""
        SELECT current_database(), current_user, current_setting('port'),
               host(inet_server_addr())::text
    """)).one()

if (database, user, port, host) != (
    "camp_operations_test", "campops_test", "5433", "127.0.0.1"
):
    raise SystemExit(
        f"DATABASE SAFETY CHECK FAILED: PostgreSQL returned {(database, user, port, host)!r}."
    )

print(f"DATABASE SAFETY CHECK PASSED: {database} as {user} on {host}:{port}")
PY

echo "Applying employment lifecycle migration to the isolated test database..."
.venv/bin/alembic upgrade 5a7c9e2d1f40
echo "TEST DATABASE MIGRATION COMPLETED SUCCESSFULLY."
