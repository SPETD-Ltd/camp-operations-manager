import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parents[1]
PROJECT = BACKEND.parents[1]
BACKUP_DIR = PROJECT / "07_Implementation" / "Backups" / "Database"
ENV_FILE = BACKEND / ".env"

load_dotenv(ENV_FILE)

required = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
missing = [key for key in required if not os.environ.get(key)]

if missing:
    sys.exit(f"Missing database settings in .env: {', '.join(missing)}")

BACKUP_DIR.mkdir(parents=True, exist_ok=True)

timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
filename = f"camp_operations_{timestamp}.dump"
final_path = BACKUP_DIR / filename
temp_path = BACKUP_DIR / f"{filename}.partial"

environment = os.environ.copy()
environment["PGPASSWORD"] = os.environ["DB_PASSWORD"]

command = [
    "pg_dump",
    "--format=custom",
    "--no-owner",
    "--no-acl",
    "--host", os.environ["DB_HOST"],
    "--port", os.environ["DB_PORT"],
    "--username", os.environ["DB_USER"],
    "--dbname", os.environ["DB_NAME"],
    "--file", str(temp_path),
]

try:
    print("Creating database backup...")
    subprocess.run(command, env=environment, check=True)

    if not temp_path.exists() or temp_path.stat().st_size == 0:
        raise RuntimeError("Backup file is missing or empty.")

    print("Verifying backup integrity...")
    verification = subprocess.run(
        ["pg_restore", "--list", str(temp_path)],
        capture_output=True,
        text=True,
        check=True,
    )

    if not verification.stdout.strip():
        raise RuntimeError("Backup verification returned no archive contents.")

    os.chmod(temp_path, 0o600)
    temp_path.replace(final_path)

    backups = sorted(
        BACKUP_DIR.glob("camp_operations_*.dump"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    for old_backup in backups[14:]:
        old_backup.unlink()

    print("BACKUP SUCCESSFUL")
    print(f"File: {final_path}")
    print(f"Size: {final_path.stat().st_size:,} bytes")
    print(f"Verified archive entries: {len(verification.stdout.splitlines())}")
    print(f"Backups retained: {min(len(backups), 14)}")

except Exception as error:
    temp_path.unlink(missing_ok=True)
    sys.exit(f"BACKUP FAILED: {error}")
