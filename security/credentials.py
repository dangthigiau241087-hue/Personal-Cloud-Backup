import json
import os
from pathlib import Path
import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError

# Xác định đường dẫn tuyệt đối tới thư mục gốc dự án và tệp credentials của AWS
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"
AWS_CREDENTIALS_PATH = Path.home() / ".aws" / "credentials"


def load_project_config() -> dict:
    """Đọc cấu hình dự án từ tệp config.json."""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy tệp {CONFIG_PATH}. Hãy sao chép từ config.example.json."
        )
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def update_aws_credentials_file(raw_block: str) -> None:
    """Ghi đè nhanh khối [default] mới từ Learner Lab vào ~/.aws/credentials."""
    AWS_CREDENTIALS_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned = raw_block.strip()
    if not cleaned.startswith("[default]"):
        cleaned = "[default]\n" + cleaned
    with open(AWS_CREDENTIALS_PATH, "w", encoding="utf-8") as f:
        f.write(cleaned + "\n")
    print(f"[OK] Đã cập nhật khóa tạm thời mới tại: {AWS_CREDENTIALS_PATH}")


def load_and_verify_environment() -> dict:
    """
    Nạp AWS Temporary Credentials và cấu hình Restic vào biến môi trường (os.environ),
    đồng thời kiểm tra tính hợp lệ của phiên qua AWS STS.
    """
    config = load_project_config()
    region = config.get("aws_region", "us-east-1")
    bucket_name = config["s3_bucket"]
    restic_password = config["restic_password"]

    # 1. Lấy thông tin khóa từ ~/.aws/credentials thông qua Boto3 Session
    session = boto3.Session(region_name=region)
    creds = session.get_credentials()
    if creds is None:
        raise NoCredentialsError()

    frozen_creds = creds.get_frozen_credentials()

    # 2. Xác thực phiên làm việc với AWS STS trước khi nạp môi trường
    sts_client = session.client("sts")
    identity = sts_client.get_caller_identity()

    # 3. Nạp tự động 6 biến môi trường cho AWS SDK và Restic CLI
    os.environ["AWS_ACCESS_KEY_ID"] = frozen_creds.access_key
    os.environ["AWS_SECRET_ACCESS_KEY"] = frozen_creds.secret_key
    if frozen_creds.token:
        os.environ["AWS_SESSION_TOKEN"] = frozen_creds.token
    os.environ["AWS_DEFAULT_REGION"] = region

    os.environ["RESTIC_REPOSITORY"] = f"s3:s3.{region}.amazonaws.com/{bucket_name}"
    os.environ["RESTIC_PASSWORD"] = restic_password

    return {
        "account_id": identity["Account"],
        "arn": identity["Arn"],
        "region": region,
        "restic_repository": os.environ["RESTIC_REPOSITORY"],
    }


if __name__ == "__main__":
    print("=== KIỂM TRA NẠP CREDENTIALS & CẤU HÌNH RESTIC ===")
    try:
        info = load_and_verify_environment()
        print("[OK] Xác thực AWS STS thành công!")
        print(f"     - Account ID : {info['account_id']}")
        print(f"     - IAM Role   : {info['arn']}")
        print(f"     - Region     : {info['region']}")
        print(f"     - Restic Repo: {info['restic_repository']}")
        print("[OK] Toàn bộ biến môi trường AWS & RESTIC đã sẵn sàng.")
    except (NoCredentialsError, PartialCredentialsError):
        print("[LỖI] Chưa tìm thấy khóa AWS. Hãy cập nhật tệp ~/.aws/credentials.")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "ExpiredToken":
            print("[LỖI] Phiên Learner Lab đã hết hạn (ExpiredToken). Hãy Start Lab và lấy khóa mới!")
        else:
            print(f"[LỖI AWS] {code}: {e.response['Error']['Message']}")
    except Exception as ex:
        print(f"[LỖI HỆ THỐNG] {ex}")