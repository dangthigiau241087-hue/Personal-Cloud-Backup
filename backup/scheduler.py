from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from botocore.exceptions import BotoCoreError

from .backup import BackupError, backup_directory

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "sample_data"
DEFAULT_LOG_FILE = PROJECT_ROOT / "reports" / "backup_log.txt"


def run_scheduled_backup(
    source_directory: str | Path = DEFAULT_SOURCE,
    log_file: str | Path = DEFAULT_LOG_FILE,
    tag: str = "scheduled",
) -> int:
    source = Path(source_directory)
    log_path = Path(log_file)
    try:
        backup_directory(source, tags=[tag] if tag else None, log_file=log_path)
    except BackupError as exc:
        print(f"THẤT BẠI {exc}")
        return 1
    except (OSError, ValueError, subprocess.SubprocessError, BotoCoreError) as exc:
        print(f"THẤT BẠI: {type(exc).__name__}")
        return 1
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a scheduled Restic backup")
    parser.add_argument("--source", default=str(DEFAULT_SOURCE))
    parser.add_argument("--log-file", default=str(DEFAULT_LOG_FILE))
    parser.add_argument("--tag", default="scheduled")
    args = parser.parse_args()
    raise SystemExit(run_scheduled_backup(args.source, args.log_file, args.tag))


if __name__ == "__main__":
    main()
