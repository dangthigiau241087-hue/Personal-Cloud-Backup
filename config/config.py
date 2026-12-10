"""Cấu hình không bí mật cho S3 và kho Restic.

Thông tin này được đọc từ biến môi trường. Không đặt AWS key hay mật khẩu trong tệp này.
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class BackupConfig:
    """Các giá trị cấu hình cần cho module sao lưu."""

    aws_region: str
    bucket_name: str
    kms_key_id: str
    restic_repository: str


def load_config() -> BackupConfig:
    """Đọc cấu hình môi trường; báo rõ nếu thiếu giá trị bắt buộc."""
    required = {
        "AWS_REGION": os.getenv("AWS_REGION", ""),
        "S3_BUCKET_NAME": os.getenv("S3_BUCKET_NAME", ""),
        "S3_KMS_KEY_ID": os.getenv("S3_KMS_KEY_ID", ""),
        "RESTIC_REPOSITORY": os.getenv("RESTIC_REPOSITORY", ""),
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise ValueError("Thiếu biến môi trường: " + ", ".join(missing))
    return BackupConfig(
        aws_region=required["AWS_REGION"],
        bucket_name=required["S3_BUCKET_NAME"],
        kms_key_id=required["S3_KMS_KEY_ID"],
        restic_repository=required["RESTIC_REPOSITORY"],
    )
