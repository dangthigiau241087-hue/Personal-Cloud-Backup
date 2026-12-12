import sys
from datetime import datetime
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

# Đảm bảo import được module security từ thư mục gốc dự án
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from security.credentials import load_and_verify_environment, load_project_config


def send_sns_notification(subject: str, message: str) -> str:
    """
    Gửi thông báo tới Amazon SNS Topic đã cấu hình trong config.json.
    Trả về MessageId nếu đẩy thông điệp lên SNS thành công.
    """
    # 1. Nạp và xác thực thông tin phiên AWS từ security/credentials.py
    env_info = load_and_verify_environment()
    config = load_project_config()

    topic_arn = config.get("sns_topic_arn", "").strip()
    if not topic_arn:
        raise ValueError("Chưa cấu hình 'sns_topic_arn' trong tệp config.json.")

    # 2. Khởi tạo SNS client và phát thông điệp (Publish)
    sns_client = boto3.client("sns", region_name=env_info["region"])
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    full_message = (
        f"HỆ THỐNG SAO LƯU DỮ LIỆU CÁ NHÂN LÊN AMAZON S3\n"
        f"Thời gian ghi nhận: {timestamp}\n"
        f"AWS Account ID    : {env_info['account_id']}\n"
        f"Kho lưu trữ       : {env_info['restic_repository']}\n"
        f"{'-' * 50}\n"
        f"{message}\n"
    )

    response = sns_client.publish(
        TopicArn=topic_arn,
        Subject=subject[:100],  # AWS SNS giới hạn tiêu đề tối đa 100 ký tự
        Message=full_message,
    )
    return response["MessageId"]


if __name__ == "__main__":
    print("=== KIỂM TRA HÀM GỬI THÔNG BÁO AMAZON SNS ===")
    try:
        test_subject = "[Cloud Backup] Kiem tra ket noi Amazon SNS"
        test_body = "Day la thong bao thu nghiem tu module notification/notification.py."
        msg_id = send_sns_notification(test_subject, test_body)
        print("[OK] Đã gọi API SNS Publish thành công!")
        print(f"     - Message ID: {msg_id}")
    except ClientError as e:
        print(f"[LỖI AWS SNS] {e.response['Error']['Code']}: {e.response['Error']['Message']}")
    except Exception as ex:
        print(f"[LỖI HỆ THỐNG] {ex}")