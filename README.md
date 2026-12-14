# Hệ thống sao lưu dữ liệu cá nhân lên Amazon S3

Đồ án học phần **Điện toán đám mây** — xây dựng công cụ sao lưu dữ liệu từ máy tính cá nhân lên Amazon S3 bằng **Python** và **Restic**, hỗ trợ mã hóa, quản lý phiên bản, khôi phục và kiểm tra tính toàn vẹn.

> Trạng thái: Module Backup dùng Restic đã được triển khai và chạy thử tạo snapshot trên S3; các module khác đang được phát triển.

## Mục tiêu

- Sao lưu thư mục được chọn lên S3 và quản lý các snapshot bằng Restic.
- Bảo vệ dữ liệu bằng mã hóa; tìm hiểu S3 Versioning, SSE-KMS và Lifecycle.
- Khôi phục file hoặc thư mục từ snapshot đã chọn.
- Kiểm tra tính toàn vẹn sau sao lưu và khảo sát cảnh báo SNS nếu môi trường cho phép.
- Ghi nhận kết quả thử nghiệm và ước tính chi phí lưu trữ.

## Công nghệ dự kiến

Python · Restic · Amazon S3 · AWS KMS · S3 Versioning · S3 Lifecycle · Boto3 · Amazon SNS

Một số dịch vụ có thể bị giới hạn bởi quyền của AWS Academy Learner Lab; nhóm sẽ ghi rõ tính năng nào đã triển khai và kiểm thử thực tế.

## Phân công

| Thành viên | Phụ trách chính |
|---|---|
| Trần Đặng Thị Kim Cương (24110173) | Backup, S3 Storage, snapshot, Lifecycle và phân tích chi phí |
| Lê Nguyễn Thanh Hiền (24110210) | Restore, Verify, SNS, credentials và kiểm thử bảo mật |

Hai thành viên phối hợp tích hợp và kiểm thử toàn hệ thống. Lịch sử commit và Pull Request ghi nhận quá trình đóng góp.

## Cấu trúc dự án

Nhóm sẽ bổ sung mã nguồn theo từng giai đoạn vào các thư mục **config/**, **backup/**, **restore/**, **security/**, **verification/**, **notification/**, **monitoring/** và **tests/**. Tài liệu tiến độ, báo cáo tuần và minh chứng được lưu trong [docs/](docs/README.md).

## Bắt đầu

### Chạy thử module Backup trên Git Bash

Chạy tại thư mục gốc trong Git Bash. Điền credentials còn hạn; không commit các giá trị thật.

```bash
export AWS_ACCESS_KEY_ID="<access-key>"
export AWS_SECRET_ACCESS_KEY="<secret-key>"
export AWS_SESSION_TOKEN="<session-token>"
export AWS_DEFAULT_REGION="us-east-1"
export RESTIC_REPOSITORY="s3:s3.us-east-1.amazonaws.com/personal-cloud-backup-24110173/restic-repo"
export RESTIC_PASSWORD="<mat_khau_restic>"
```

`RESTIC_PASSWORD` phải giống mật khẩu đã khởi tạo repository. Repository `restic-repo` hiện tại đã khởi tạo; không chạy `restic init` lại. Mỗi lần test, chạy lại lệnh backup và xác minh bên dưới; chỉ cập nhật AWS credentials khi Learner Lab cấp thông tin mới.

Thư mục `data/sample_data` có ba file giả lập (CSV, JSON, TXT) để kiểm tra các loại file:

```bash
py - <<'PY'
from backup.backup import backup_directory

result = backup_directory("data/sample_data", "personal-cloud-backup-24110173", "us-east-1", "restic-repo")
print(result.stdout or result.stderr or "")
PY
```

Thấy `snapshot ... saved` là backup thành công. `restic ls latest` sẽ liệt kê ba file. Xác minh:

```bash
restic --repo "$RESTIC_REPOSITORY" snapshots
restic --repo "$RESTIC_REPOSITORY" ls latest
```

Backup ghi dữ liệu thật lên S3 và có thể phát sinh phí.

## An toàn thông tin

Repo này công khai. Không đưa lên GitHub AWS access key, secret key, session token, mật khẩu Restic, dữ liệu cá nhân, bản sao lưu thật hoặc log chưa rà soát. Khi thử nghiệm, chỉ dùng dữ liệu không nhạy cảm và che thông tin nhạy cảm trong ảnh minh chứng.

## Báo cáo và tiến độ

Xem [docs/README.md](docs/README.md) để biết cách sắp xếp báo cáo tuần, worklog và minh chứng.
