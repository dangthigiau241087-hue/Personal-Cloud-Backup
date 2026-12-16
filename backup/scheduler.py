from __future__ import annotations

import argparse
import subprocess
from datetime import datetime
from pathlib import Path

from botocore.exceptions import BotoCoreError

from .backup import backup_directory

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "sample_data"
DEFAULT_LOG_FILE = PROJECT_ROOT / "reports" / "backup_log.txt"


def append_log(log_file: Path, message: str) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def run_scheduled_backup(
    source_directory: str | Path = DEFAULT_SOURCE,
    log_file: str | Path = DEFAULT_LOG_FILE,
    tag: str = "scheduled",
) -> int:
    source = Path(source_directory)
    log_path = Path(log_file)
    append_log(log_path, f"Bắt đầu sao lưu: {source}")

    try:
        result = backup_directory(source, tags=[tag] if tag else None)
    except (OSError, ValueError, subprocess.SubprocessError, BotoCoreError) as exc:
        output = " | ".join(
            text.strip()
            for text in (getattr(exc, "stdout", None), getattr(exc, "stderr", None))
            if text and text.strip()
        )
        append_log(log_path, f"THẤT BẠI: {output or exc}")
        return 1

    output = " | ".join(
        line.strip()
        for stream in (result.stdout, result.stderr)
        for line in stream.splitlines()
        if line.strip()
    )
    append_log(log_path, f"THÀNH CÔNG: {output or 'Restic hoàn tất.'}")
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
