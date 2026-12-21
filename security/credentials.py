import configparser
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Union

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"
AWS_CREDS_PATH = Path.home() / ".aws" / "credentials"
EXPIRED_CODES = (
    "ExpiredToken",
    "ExpiredTokenException",
    "InvalidClientTokenId",
    "SignatureDoesNotMatch",
)


def load_project_config(config_path: Union[str, Path] = CONFIG_PATH) -> Dict[str, Any]:
    """Đọc và trả về toàn bộ cấu hình dự án từ tệp config.json."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy tệp cấu hình '{path}'. "
            "Hãy tạo từ 'config.example.json' và điền thông tin AWS của bạn."
        )

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def verify_aws_credentials(region_name: str = "us-east-1") -> bool:
    """Kiểm tra tính hợp lệ của AWS Temporary Credentials và kết nối tới S3."""
    try:
        sts_client = boto3.client("sts", region_name=region_name)
        identity = sts_client.get_caller_identity()

        print("=== KẾT NỐI AWS THÀNH CÔNG ===")
        print(f"Account ID : {identity.get('Account')}")
        print(f"User ID    : {identity.get('UserId')}")
        print(f"Role ARN   : {identity.get('Arn')}")

        s3_client = boto3.client("s3", region_name=region_name)
        response = s3_client.list_buckets()
        buckets = [b["Name"] for b in response.get("Buckets", [])]

        print(f"\nKết nối S3 : OK (Hiện có {len(buckets)} bucket)")
        for name in buckets:
            print(f"  - {name}")
        return True

    except (NoCredentialsError, PartialCredentialsError):
        print(
            "[LỖI] Không tìm thấy hoặc thiếu AWS Credentials trong ~/.aws/credentials.\n"
            "Chạy để làm mới: python -X utf8 -m security.credentials --refresh"
        )
        return False
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code", "Unknown")
        if error_code in EXPIRED_CODES:
            print(
                f"[LỖI] Bộ khóa tạm thời đã hết hạn hoặc không hợp lệ ({error_code}).\n"
                "Chạy để làm mới: python -X utf8 -m security.credentials --refresh"
            )
        else:
            print(f"[LỖI AWS] {error_code}: {e}")
        return False


def refresh_credentials() -> bool:
    """Dán khối [default] mới từ Learner Lab, cập nhật ~/.aws/credentials và kiểm tra lại."""
    print("Dán khối [default] từ AWS Learner Lab (AWS Details -> AWS CLI: Show), nhấn Enter trên dòng trống để lưu:")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if not line.strip():
            if lines:
                break
            continue
        lines.append(line.strip())

    data = {}
    for line in lines:
        if line.startswith("[") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        if key in ("aws_access_key_id", "aws_secret_access_key", "aws_session_token"):
            data[key] = v.strip()

    if "aws_access_key_id" not in data or "aws_secret_access_key" not in data:
        print("[LỖI] Thiếu aws_access_key_id hoặc aws_secret_access_key. Giữ nguyên tệp cũ.")
        return False

    AWS_CREDS_PATH.parent.mkdir(parents=True, exist_ok=True)
    parser = configparser.ConfigParser(interpolation=None)
    if AWS_CREDS_PATH.exists():
        parser.read(AWS_CREDS_PATH, encoding="utf-8")
    parser["default"] = data
    with open(AWS_CREDS_PATH, "w", encoding="utf-8") as f:
        parser.write(f, space_around_delimiters=False)

    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        os.environ.pop(k, None)

    print(f"\n[OK] Đã cập nhật {AWS_CREDS_PATH}. Đang xác thực lại...\n")
    return verify_aws_credentials()


def load_and_verify_environment(config_path: Union[str, Path] = CONFIG_PATH) -> Dict[str, str]:
    """
    Đọc cấu hình từ config.json và thông tin xác thực từ ~/.aws/credentials,
    nạp đầy đủ biến môi trường cho Restic CLI và xác thực phiên AWS STS.
    """
    config = load_project_config(config_path)

    region = config.get("aws_region", "us-east-1")
    bucket = config.get("s3_bucket", "").strip()
    s3_prefix = config.get("s3_prefix", "restic-repo").strip("/")
    restic_password = config.get("restic_password", "").strip()
    sns_topic_arn = config.get("sns_topic_arn", "").strip()
    cloudwatch_log_group = config.get("cloudwatch_log_group", "/personal-backup/logs").strip()

    if not bucket or not restic_password:
        raise ValueError("Thiếu 's3_bucket' hoặc 'restic_password' trong tệp config.json.")

    session = boto3.Session(region_name=region)
    creds = session.get_credentials()
    if creds is None:
        raise RuntimeError(
            "Không tìm thấy thông tin xác thực AWS. "
            "Chạy: python -X utf8 -m security.credentials --refresh"
        )

    try:
        identity = session.client("sts", region_name=region).get_caller_identity()
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "Unknown")
        if code in EXPIRED_CODES:
            raise RuntimeError(
                f"Bộ khóa tạm thời đã hết hạn hoặc không hợp lệ ({code}). "
                "Chạy: python -X utf8 -m security.credentials --refresh"
            ) from exc
        raise

    frozen = creds.get_frozen_credentials()
    os.environ["AWS_ACCESS_KEY_ID"] = frozen.access_key
    os.environ["AWS_SECRET_ACCESS_KEY"] = frozen.secret_key
    if frozen.token:
        os.environ["AWS_SESSION_TOKEN"] = frozen.token
    os.environ["AWS_DEFAULT_REGION"] = region

    repo_base = f"s3:s3.{region}.amazonaws.com/{bucket}"
    restic_repo = f"{repo_base}/{s3_prefix}" if s3_prefix else repo_base
    os.environ["RESTIC_REPOSITORY"] = restic_repo
    os.environ["RESTIC_PASSWORD"] = restic_password

    return {
        "account_id": identity.get("Account", ""),
        "arn": identity.get("Arn", ""),
        "region": region,
        "s3_bucket": bucket,
        "s3_prefix": s3_prefix,
        "restic_repository": restic_repo,
        "sns_topic_arn": sns_topic_arn,
        "cloudwatch_log_group": cloudwatch_log_group,
    }


if __name__ == "__main__":
    ok = refresh_credentials() if "--refresh" in sys.argv else verify_aws_credentials()
    if not ok:
        sys.exit(1)
    try:
        env_info = load_and_verify_environment()
        print("\n=== NẠP CẤU HÌNH RESTIC & SNS THÀNH CÔNG ===")
        print(f"Restic Repo : {env_info['restic_repository']}")
        print(f"SNS Topic   : {env_info['sns_topic_arn']}")
    except Exception as exc:
        print(f"\n[CẢNH BÁO CẤU HÌNH] {exc}")
        sys.exit(1)