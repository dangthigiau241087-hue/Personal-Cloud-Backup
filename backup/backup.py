"""Sao lưu thư mục cục bộ lên repository Restic lưu trữ trên Amazon S3."""

import os
import re
import subprocess
from pathlib import Path
from typing import Dict, Mapping, Optional, Union
from urllib.parse import quote


def backup_directory(
    source_directory: Union[str, os.PathLike[str]],
    bucket_name: str,
    region_name: str,
    s3_prefix: str = "",
    restic_executable: str = "restic",
    env_overrides: Optional[Mapping[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Tạo snapshot Restic từ thư mục cục bộ và lưu vào repository S3.

    Repository phải được khởi tạo trước; bucket cần bật mặc định SSE-KMS nếu
    yêu cầu mã hóa phía S3. AWS credentials được đọc từ biến môi trường hoặc
    shared credentials file. Mật khẩu Restic phải được cung cấp qua
    RESTIC_PASSWORD, RESTIC_PASSWORD_FILE hoặc RESTIC_PASSWORD_COMMAND.

    Trả về kết quả tiến trình Restic. Phát sinh ValueError nếu tham số không
    hợp lệ hoặc thiếu cấu hình mật khẩu; CalledProcessError nếu Restic thất bại.
    """
    source_path = Path(source_directory).expanduser()
    if not source_path.exists():
        raise FileNotFoundError("Không tìm thấy thư mục nguồn: {}".format(source_path))
    if not source_path.is_dir():
        raise NotADirectoryError("Đường dẫn nguồn không phải thư mục: {}".format(source_path))

    if not bucket_name or not bucket_name.strip() or "/" in bucket_name or "\\" in bucket_name:
        raise ValueError("bucket_name phải là tên S3 bucket hợp lệ.")
    if not region_name or not re.fullmatch(r"[a-z0-9-]+", region_name.strip()):
        raise ValueError("region_name phải là tên AWS Region hợp lệ.")
    if "\\" in s3_prefix:
        raise ValueError("s3_prefix chỉ được dùng dấu '/' làm dấu phân cách.")

    region = region_name.strip()
    prefix = quote(s3_prefix.strip("/"), safe="/-_.~")
    repository = "s3:s3.{}.amazonaws.com/{}".format(region, bucket_name.strip())
    if prefix:
        repository = "{}/{}".format(repository, prefix)

    child_env: Dict[str, str] = os.environ.copy()
    if env_overrides is not None:
        child_env.update(env_overrides)
    child_env["AWS_DEFAULT_REGION"] = region

    password_settings = (
        "RESTIC_PASSWORD",
        "RESTIC_PASSWORD_FILE",
        "RESTIC_PASSWORD_COMMAND",
    )
    if not any(child_env.get(name) for name in password_settings):
        raise ValueError(
            "Cần cấu hình RESTIC_PASSWORD, RESTIC_PASSWORD_FILE hoặc "
            "RESTIC_PASSWORD_COMMAND để tránh yêu cầu nhập mật khẩu tương tác."
        )

    command = [
        restic_executable,
        "--repo",
        repository,
        "backup",
        "--",
        str(source_path.resolve()),
    ]
    return subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        env=child_env,
    )
