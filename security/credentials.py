import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError


def verify_aws_credentials(region_name: str = "us-east-1") -> bool:
    """Kiểm tra tính hợp lệ của AWS Temporary Credentials và kết nối tới S3."""
    try:
        # 1. Xác thực danh tính qua AWS STS
        sts_client = boto3.client("sts", region_name=region_name)
        identity = sts_client.get_caller_identity()

        print("=== KẾT NỐI AWS THÀNH CÔNG ===")
        print(f"Account ID : {identity.get('Account')}")
        print(f"User ID    : {identity.get('UserId')}")
        print(f"Role ARN   : {identity.get('Arn')}")

        # 2. Kiểm tra quyền liệt kê danh sách Amazon S3 Bucket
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


if __name__ == "__main__":
    verify_aws_credentials()