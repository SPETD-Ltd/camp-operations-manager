#!/usr/bin/env bash

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"

cd "$BACKEND_DIR"
if [ $? -ne 0 ]; then
    echo "ERROR: Could not enter Backend directory."
    exit 1
fi

if [ ! -f .env.test ]; then
    echo "ERROR: .env.test is missing."
    echo "No tests were run."
    exit 1
fi

if [ ! -f .venv/bin/activate ]; then
    echo "ERROR: Backend virtual environment is missing."
    echo "No tests were run."
    exit 1
fi

source .venv/bin/activate

set -a
source .env.test
set +a

export APP_ENV=development
export PYTHONPATH="$BACKEND_DIR${PYTHONPATH:+:$PYTHONPATH}"

if [ "$CAMP_OPS_TEST_MODE" != "1" ] ||
   [ "$DB_NAME" != "camp_operations_test" ] ||
   [ "$DB_USER" != "campops_test" ]; then
    echo "ERROR: Test configuration failed its preliminary checks."
    echo "No tests were run."
    exit 1
fi

echo "========== CAMP OPERATIONS TEST RUNNER =========="
echo "Backend: $BACKEND_DIR"
echo "Database: $DB_NAME"
echo "Role: $DB_USER"
echo

python -m pytest "$@"
RESULT=$?

if [ "$RESULT" -eq 0 ]; then
    echo
    echo "TEST COMMAND COMPLETED SUCCESSFULLY."
else
    echo
    echo "TEST COMMAND FAILED. Exit code: $RESULT"
fi

exit "$RESULT"
