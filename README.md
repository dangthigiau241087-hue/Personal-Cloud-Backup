# Personal Cloud Backup

Đồ án học phần Điện toán đám mây: sao lưu dữ liệu máy tính cá nhân lên Amazon S3 bằng Python và Restic, có mã hóa, quản lý snapshot, khôi phục và kiểm tra tính toàn vẹn.

## Tài liệu đồ án

Báo cáo và minh chứng theo tuần được lưu trong [docs/](docs/README.md). Mỗi thành viên cập nhật worklog và nộp báo cáo tuần tương ứng.

## Phân công

- **SV1 — Backup & Storage:** S3, Versioning, mã hóa, Lifecycle, backup, snapshot và phân tích chi phí.
- **SV2 — Restore & Security:** restore, verify, SNS, credentials và kiểm thử bảo mật.

## Cấu trúc dự kiến

```text
config/        Cấu hình ứng dụng không bí mật
backup/        Sao lưu, snapshot, lịch chạy
restore/       Khôi phục snapshot và phiên bản
security/      Kiểm tra credentials và mã hóa
verification/  Kiểm tra tính toàn vẹn
notification/  Cảnh báo SNS
monitoring/    Log và phân tích chi phí
tests/         Kiểm thử
data/          Dữ liệu mẫu không nhạy cảm
reports/       Báo cáo kết quả đã rà soát
 docs/         Báo cáo tuần, kiến trúc và minh chứng
```

## Bảo mật

Không commit AWS access key, secret key, session token, mật khẩu Restic, dữ liệu cá nhân hoặc log có thông tin nhạy cảm. Repo công khai; chỉ tải lên tài liệu đã rà soát và che thông tin nhạy cảm. Không lưu credentials trong mã nguồn hoặc báo cáo.

## Cách cộng tác

Mỗi sinh viên dùng tài khoản GitHub riêng, commit phần việc của mình với nội dung rõ ràng; nên mở Pull Request để thành viên còn lại xem xét trước khi gộp vào main.
