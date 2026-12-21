"""Tạo, liệt kê và tra cứu chi tiết Snapshot Restic."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Mapping, Sequence

from .backup import (
    backup_directory,
    build_repository_url,
    build_restic_env,
    load_backup_settings,
)


def create_snapshot(
    source_directory: str | Path,
    bucket: str | None = None,
    region: str | None = None,
    prefix: str | None = None,
    tags: Sequence[str] | None = None,
    restic_executable: str = "restic",
    env_overrides: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return backup_directory(
        source_directory,
        bucket,
        region,
        prefix,
        restic_executable,
        env_overrides,
        tags,
    )


def list_snapshots(
    bucket: str | None = None,
    region: str | None = None,
    prefix: str | None = None,
    as_json: bool = False,
    restic_executable: str = "restic",
    env_overrides: Mapping[str, str] | None = None,
) -> list[dict] | str:
    restic = shutil.which(restic_executable)
    if not restic:
        raise FileNotFoundError("Không tìm thấy lệnh 'restic' trong PATH.")
    bucket, region, prefix = load_backup_settings(bucket, region, prefix)

    command = [
        restic,
        "--repo",
        build_repository_url(bucket, region, prefix),
        "snapshots",
    ]
    if as_json:
        command.append("--json")

    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=build_restic_env(region, env_overrides),
    )
    if not as_json:
        return result.stdout

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Restic trả về JSON Snapshot không hợp lệ.") from exc
    if not isinstance(data, list):
        raise RuntimeError("Restic trả về dữ liệu Snapshot không hợp lệ.")
    return data


def display_snapshots_table(snapshots: list[dict]) -> None:
    print(f"Tổng số Snapshot: {len(snapshots)}")
    if not snapshots:
        print("[THÔNG BÁO] Kho lưu trữ chưa có Snapshot.")
        return

    print(f"{'NO':<5} {'SHORT ID':<10} {'TIME':<20} {'HOSTNAME':<20} {'TAG':<20} PATH")
    for index, snapshot in enumerate(snapshots, 1):
        snapshot_id = snapshot.get("id") or ""
        raw_time = snapshot.get("time") or ""
        time_text = raw_time[:19].replace("T", " ") if len(raw_time) >= 19 else raw_time
        print(
            f"{index:<5} {snapshot.get('short_id') or snapshot_id[:8]:<10} "
            f"{time_text:<20} {snapshot.get('hostname') or 'unknown':<20} "
            f"{', '.join(snapshot.get('tags') or []) or '-':<20} "
            f"{', '.join(snapshot.get('paths') or []) or '-'}"
        )


def display_snapshot_details(snapshots: list[dict], snapshot_id: str) -> None:
    if not re.fullmatch(r"[0-9a-fA-F]{8,64}", snapshot_id):
        raise ValueError("ID Snapshot phải gồm 8 đến 64 ký tự hexadecimal.")
    matches = [item for item in snapshots if (item.get("id") or "").startswith(snapshot_id.lower())]
    if not matches:
        raise LookupError(f"Không tìm thấy Snapshot có ID '{snapshot_id}'.")
    if len(matches) > 1:
        raise ValueError("ID khớp nhiều Snapshot. Hãy nhập ID dài hơn.")

    snapshot = matches[0]
    print(f"ID       : {snapshot['id']}")
    print(f"TIME     : {snapshot.get('time') or '-'}")
    print(f"HOSTNAME : {snapshot.get('hostname') or '-'}")
    print(f"PATH     : {', '.join(snapshot.get('paths') or []) or '-'}")
    print(f"TAG      : {', '.join(snapshot.get('tags') or []) or '-'}")
    print(f"PARENT   : {snapshot.get('parent') or '-'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create, list or inspect Restic snapshots")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--create", metavar="SOURCE")
    group.add_argument("--list", action="store_true")
    group.add_argument("--show", metavar="SNAPSHOT_ID")
    parser.add_argument("--bucket")
    parser.add_argument("--region")
    parser.add_argument("--prefix")
    parser.add_argument("--tag", action="append", default=[], dest="tags")
    args = parser.parse_args()

    try:
        if args.create:
            result = create_snapshot(
                args.create,
                args.bucket,
                args.region,
                args.prefix,
                args.tags,
            )
            print(result.stdout.strip())
        else:
            data = list_snapshots(
                args.bucket,
                args.region,
                args.prefix,
                as_json=True,
            )
            if args.show:
                display_snapshot_details(data, args.show)
            else:
                display_snapshots_table(data)
    except LookupError as exc:
        parser.exit(1, f"[LỖI] {exc}\n")
    except (FileNotFoundError, NotADirectoryError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        parser.exit(1, f"[LỖI] {detail}\n")


if __name__ == "__main__":
    main()
