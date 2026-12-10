# Hệ thống sao lưu dữ liệu cá nhân lên Amazon S3

Đồ án học phần **Điện toán đám mây** — xây dựng công cụ sao lưu dữ liệu từ máy tính cá nhân lên Amazon S3 bằng **Python** và **Restic**, hỗ trợ mã hóa, quản lý phiên bản, khôi phục và kiểm tra tính toàn vẹn.

> Trạng thái: Đang khởi tạo dự án. Các chức năng sẽ được cập nhật theo tiến độ thực hiện và kiểm thử.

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

Hướng dẫn cài đặt, cấu hình và chạy thử sẽ được cập nhật khi các chức năng đầu tiên sẵn sàng. Không chạy chương trình với dữ liệu thật cho tới khi nhóm đã kiểm tra cấu hình và quy trình khôi phục.

## An toàn thông tin

Repo này công khai. Không đưa lên GitHub AWS access key, secret key, session token, mật khẩu Restic, dữ liệu cá nhân, bản sao lưu thật hoặc log chưa rà soát. Chỉ dùng dữ liệu mẫu và che thông tin nhạy cảm trong ảnh minh chứng.

## Báo cáo và tiến độ

Xem [docs/README.md](docs/README.md) để biết cách sắp xếp báo cáo tuần, worklog và minh chứng.
