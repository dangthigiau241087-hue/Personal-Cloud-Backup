from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Mapping, Sequence
from urllib.parse import quote

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectTimeoutError,
    EndpointConnectionError,
    NoCredentialsError,
    PartialCredentialsError,
    ProxyConnectionError,
    ReadTimeoutError,
)


DEFAULT_BUCKET = "personal-cloud-backup-24110173"
DEFAULT_REGION = "us-east-1"
DEFAULT_PREFIX = "restic-repo"
DEFAULT_LOG_FILE = Path(__file__).resolve().parents[1] / "reports" / "backup_log.txt"


class BackupError(RuntimeError):
    """Lỗi Backup có mã phân loại và thông báo đã lọc thông tin nhạy cảm."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


def sanitize_output(text: str, env: Mapping[str, str] | None = None) -> str:
    """Che thông tin xác thực đã biết trước khi ghi log hoặc hiển thị lỗi."""
    keys = (
        "RESTIC_PASSWORD", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN",
    )
    values = [source.get(key, "") for source in (os.environ, env or {}) for key in keys]
    for value in sorted(set(filter(None, values)), key=len, reverse=True):
        text = text.replace(value, "***REDACTED***")
    return text


def append_log(log_file: str | Path, message: str) -> None:
    path = Path(log_file)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"[{timestamp}] {' | '.join(message.splitlines())}\n")
    except OSError:
        raise BackupError(
            "LOG_WRITE_FAILED",
            "Không ghi được log. Hãy kiểm tra kết quả trước khi chạy lại Backup.",
        ) from None


def backup_error_code(exc: Exception, fallback: str) -> str:
    cause = exc.__cause__ or exc
    if isinstance(exc, BackupError):
        return exc.code
    if isinstance(cause, (NoCredentialsError, PartialCredentialsError)):
        return "MISSING_AWS_CREDS"
    if isinstance(cause, ClientError):
        code = cause.response.get("Error", {}).get("Code", "")
        if code in (
            "ExpiredToken", "ExpiredTokenException", "InvalidClientTokenId",
            "InvalidAccessKeyId", "SignatureDoesNotMatch", "InvalidToken",
        ):
            return "AWS_CREDS_INVALID"
        return "ACCESS_DENIED" if code in ("AccessDenied", "AccessDeniedException", "403") else "AWS_ERROR"
    if isinstance(cause, (
        EndpointConnectionError, ConnectTimeoutError, ProxyConnectionError, ReadTimeoutError,
    )):
        return "NETWORK_ERROR"
    if isinstance(exc, RuntimeError) and "Không tìm thấy thông tin xác thực AWS" in str(exc):
        return "MISSING_AWS_CREDS"
    if isinstance(exc, subprocess.TimeoutExpired):
        return "TIMEOUT"
    if isinstance(exc, subprocess.CalledProcessError):
        codes = {
            3: "BACKUP_INCOMPLETE", 10: "REPOSITORY_NOT_FOUND",
            11: "REPOSITORY_LOCKED", 12: "AUTH_RESTIC_FAILED",
        }
        output = f"{exc.stderr or ''} {exc.stdout or ''}".lower()
        if exc.returncode in codes:
            return codes[exc.returncode]
        for code, patterns in (
            ("AWS_CREDS_INVALID", ("expiredtoken", "invalidaccesskeyid", "signaturedoesnotmatch", "invalidtoken")),
            ("ACCESS_DENIED", ("accessdenied", "access denied", "forbidden")),
            ("AUTH_RESTIC_FAILED", ("wrong password", "no key found")),
            ("NETWORK_ERROR", ("no such host", "connection refused", "connection reset", "i/o timeout")),
        ):
            if any(pattern in output for pattern in patterns):
                return code
        return "RESTIC_FAILED"
    return fallback


def load_backup_settings(
    bucket_name: str | None = None,
    region_name: str | None = None,
    s3_prefix: str | None = None,
) -> tuple[str, str, str]:
    """Đọc cấu hình dự án, xác thực AWS và trả về thông tin repository."""
    from security.credentials import load_and_verify_environment, load_project_config

    config = load_project_config()
    if not isinstance(config, dict):
        raise ValueError("Cấu hình phải là JSON object.")
    password = config.get("restic_password", "")
    if not isinstance(password, str) or not password.strip():
        raise BackupError("MISSING_RESTIC_PASSWORD", "Thiếu restic_password trong config.json.")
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
    *,
    timeout_seconds: float = 1800,
    log_file: str | Path | None = None,
) -> subprocess.CompletedProcess[str]:
    log_path = log_file if log_file is not None else DEFAULT_LOG_FILE
    env = dict(env_overrides or {})
    stage = "INVALID_SOURCE"
    try:
        source = validate_source_dir(source_directory)
        stage = "INVALID_CONFIG"
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("Timeout phải lớn hơn 0 và hữu hạn.")
        stage = "RESTIC_NOT_FOUND"
        restic = shutil.which(restic_executable)
        if not restic:
            raise FileNotFoundError("Không tìm thấy lệnh Restic trong PATH.")
        stage = "INVALID_CONFIG"
        bucket_name, region_name, s3_prefix = load_backup_settings(
            bucket_name, region_name, s3_prefix,
        )
        env = build_restic_env(region_name, env_overrides)
        command = [
            restic, "--repo", build_repository_url(bucket_name, region_name, s3_prefix), "backup",
        ]
        for tag in tags or ():
            if tag.strip():
                command.extend(["--tag", tag.strip()])
        command.extend(["--", str(source)])
        stage = "OS_ERROR"
        result = subprocess.run(
            command, check=True, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, timeout=timeout_seconds,
        )
    except (
        OSError, ValueError, TypeError, RuntimeError,
        subprocess.SubprocessError, BotoCoreError, ClientError,
    ) as exc:
        code = backup_error_code(exc, stage)
        if stage == "OS_ERROR" and isinstance(exc, FileNotFoundError):
            code = "RESTIC_NOT_FOUND"
        detail = exc.message if isinstance(exc, BackupError) else str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            detail = exc.stderr or exc.stdout or f"Restic thoát với mã {exc.returncode}."
        elif isinstance(exc, subprocess.TimeoutExpired):
            detail = f"Restic vượt giới hạn {timeout_seconds} giây."
        detail = sanitize_output(detail, env)
        append_log(log_path, f"THẤT BẠI [{code}] {detail}")
        raise BackupError(code, detail) from None

    result.stdout = sanitize_output(result.stdout or "", env)
    result.stderr = sanitize_output(result.stderr or "", env)
    append_log(log_path, f"THÀNH CÔNG [OK] source={source} | {result.stdout.strip()}")
    return result


def backup_and_verify(
    source_directory: str | os.PathLike[str],
    bucket_name: str | None = None,
    region_name: str | None = None,
    s3_prefix: str | None = None,
    tags: Sequence[str] | None = None,
    auto_verify: bool = True,
    *,
    timeout_seconds: float = 1800,
    log_file: str | Path | None = None,
) -> tuple[subprocess.CompletedProcess[str], dict | None]:
    """Sao lưu thư mục rồi tự động chạy restic check nếu backup thành công."""
    backup_result = backup_directory(
        source_directory, bucket_name, region_name, s3_prefix, tags=tags,
        timeout_seconds=timeout_seconds, log_file=log_file,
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
    parser.add_argument("--timeout", type=float, default=1800)
    parser.add_argument("--log-file", default=str(DEFAULT_LOG_FILE))
    args = parser.parse_args()

    try:
        result, verify_result = backup_and_verify(
            args.source,
            args.bucket,
            args.region,
            args.prefix,
            tags=args.tags,
            auto_verify=not args.no_verify,
            timeout_seconds=args.timeout,
            log_file=args.log_file,
        )
        print(result.stdout.strip())
        if verify_result is not None:
            from verification.verify import print_verify_report

            print_verify_report(verify_result)
            if not verify_result["ok"]:
                code = verify_result["exit_code"]
                parser.exit(code if code > 0 else 1)
    except BackupError as exc:
        parser.exit(1, f"THẤT BẠI {exc}\n")
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        parser.exit(1, f"[LỖI] {detail}\n")


if __name__ == "__main__":
    main()
