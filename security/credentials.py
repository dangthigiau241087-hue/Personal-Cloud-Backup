import json
import os
from pathlib import Path
from typing import Any, Dict, Union

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"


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
        print("[LỖI] Không tìm thấy hoặc thiếu thông tin AWS Credentials trong ~/.aws/credentials.")
        return False
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code", "Unknown")
        if error_code in ("ExpiredToken", "InvalidClientTokenId", "SignatureDoesNotMatch"):
            print(f"[LỖI] Bộ khóa tạm thời đã hết hạn hoặc không hợp lệ ({error_code}). Hãy lấy lại khóa mới từ Learner Lab.")
        else:
            print(f"[LỖI AWS] {error_code}: {e}")
        return False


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
            "Không tìm thấy thông tin xác thực AWS. Vui lòng cập nhật ~/.aws/credentials từ Learner Lab."
        )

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

    sts_client = boto3.client("sts", region_name=region)
    identity = sts_client.get_caller_identity()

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
    if verify_aws_credentials():
        try:
            env_info = load_and_verify_environment()
            print("\n=== NẠP CẤU HÌNH RESTIC & SNS THÀNH CÔNG ===")
            print(f"Restic Repo : {env_info['restic_repository']}")
            print(f"SNS Topic   : {env_info['sns_topic_arn']}")
        except Exception as exc:
            print(f"\n[CẢNH BÁO CẤU HÌNH] {exc}")