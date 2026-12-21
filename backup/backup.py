from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Mapping, Sequence
from urllib.parse import quote


DEFAULT_BUCKET = "personal-cloud-backup-24110173"
DEFAULT_REGION = "us-east-1"
DEFAULT_PREFIX = "restic-repo"


def load_backup_settings(
    bucket_name: str | None = None,
    region_name: str | None = None,
    s3_prefix: str | None = None,
) -> tuple[str, str, str]:
    """Đọc cấu hình dự án, xác thực AWS và trả về thông tin repository."""
    from security.credentials import load_and_verify_environment, load_project_config

    config = load_project_config()
    bucket = (
        bucket_name
        if bucket_name is not None
        else config.get("s3_bucket", DEFAULT_BUCKET)
    )
    region = (
        region_name
        if region_name is not None
        else config.get("aws_region", DEFAULT_REGION)
    )
    prefix = (
        s3_prefix
        if s3_prefix is not None
        else config.get("s3_prefix", DEFAULT_PREFIX)
    )
    build_repository_url(bucket, region, prefix)
    load_and_verify_environment()
    return bucket, region, prefix


def build_repository_url(
    bucket_name: str,
    region_name: str = DEFAULT_REGION,
    s3_prefix: str = DEFAULT_PREFIX,
) -> str:
    bucket = bucket_name.strip()
    region = region_name.strip()
    prefix = s3_prefix.strip().strip("/")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket):
        raise ValueError("Tên S3 bucket không hợp lệ.")
    if not re.fullmatch(r"[a-z0-9-]+", region):
        raise ValueError("Tên AWS Region không hợp lệ.")
    if "\\" in prefix:
        raise ValueError("S3 prefix chỉ được phân cách bằng '/'.")

    base = f"s3:s3.{region}.amazonaws.com/{bucket}"
    return f"{base}/{quote(prefix, safe='/-_.~')}" if prefix else base


def build_restic_env(
    region_name: str = DEFAULT_REGION,
    env_overrides: Mapping[str, str] | None = None,
) -> dict[str, str]:
    env = os.environ.copy()
    env["AWS_DEFAULT_REGION"] = region_name.strip()
    if env_overrides:
        env.update(env_overrides)

    password_names = (
        "RESTIC_PASSWORD",
        "RESTIC_PASSWORD_FILE",
        "RESTIC_PASSWORD_COMMAND",
    )
    if not any(env.get(name) for name in password_names):
        raise ValueError("Thiếu mật khẩu Restic.")
    return env


def validate_source_dir(source_directory: str | os.PathLike[str]) -> Path:
    source = Path(source_directory).expanduser()
    if not source.exists():
        raise FileNotFoundError(f"Không tìm thấy thư mục nguồn: {source}")
    if not source.is_dir():
        raise NotADirectoryError(f"Đường dẫn nguồn không phải thư mục: {source}")
    return source.resolve()


def backup_directory(
    source_directory: str | os.PathLike[str],
    bucket_name: str | None = None,
    region_name: str | None = None,
    s3_prefix: str | None = None,
    restic_executable: str = "restic",
    env_overrides: Mapping[str, str] | None = None,
    tags: Sequence[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    source = validate_source_dir(source_directory)
    restic = shutil.which(restic_executable)
    if not restic:
        raise FileNotFoundError("Không tìm thấy lệnh 'restic' trong PATH.")
    bucket_name, region_name, s3_prefix = load_backup_settings(
        bucket_name, region_name, s3_prefix
    )

    command = [
        restic,
        "--repo",
        build_repository_url(bucket_name, region_name, s3_prefix),
        "backup",
    ]
    for tag in tags or ():
        if tag.strip():
            command.extend(["--tag", tag.strip()])
    command.extend(["--", str(source)])

    return subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=build_restic_env(region_name, env_overrides),
    )


def backup_and_verify(
    source_directory: str | os.PathLike[str],
    bucket_name: str | None = None,
    region_name: str | None = None,
    s3_prefix: str | None = None,
    tags: Sequence[str] | None = None,
    auto_verify: bool = True,
) -> tuple[subprocess.CompletedProcess[str], dict | None]:
    """Sao lưu thư mục rồi tự động chạy restic check nếu backup thành công."""
    backup_result = backup_directory(
        source_directory, bucket_name, region_name, s3_prefix, tags=tags
    )
    if not auto_verify:
        return backup_result, None

    from verification.verify import verify_repository

    return backup_result, verify_repository()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create Restic snapshot")
    parser.add_argument("source")
    parser.add_argument("--bucket")
    parser.add_argument("--region")
    parser.add_argument("--prefix")
    parser.add_argument("--tag", action="append", default=[], dest="tags")
    parser.add_argument("--no-verify", action="store_true")
    args = parser.parse_args()

    try:
        result, verify_result = backup_and_verify(
            args.source,
            args.bucket,
            args.region,
            args.prefix,
            tags=args.tags,
            auto_verify=not args.no_verify,
        )
        print(result.stdout.strip())
        if verify_result is not None:
            from verification.verify import print_verify_report

            print_verify_report(verify_result)
            if not verify_result["ok"]:
                code = verify_result["exit_code"]
                parser.exit(code if code > 0 else 1)
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        parser.exit(1, f"[LỖI] {detail}\n")


if __name__ == "__main__":
    main()