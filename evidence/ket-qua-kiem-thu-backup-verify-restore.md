# Kết quả kiểm thử Backup, Verify và Restore

## Môi trường kiểm thử

| Hạng mục | Giá trị |
| --- | --- |
| Ngày thực hiện | 24/12/2026, giờ Việt Nam (UTC+7) |
| Nhánh Git | `develop` |
| Môi trường chạy | Windows, PowerShell trong Visual Studio Code |
| Phiên bản Restic | `0.20.0` |
| Kho lưu trữ | Restic trên Amazon S3, vùng `us-east-1` |
| Thư mục nguồn | `data/sample_data` |
| Tag lần chạy | `kiem-thu-20261224-081200624` |
| Snapshot mới | `ecdbc947` |

Trước khi kiểm thử, lệnh `py -X utf8 -m security.credentials` xác nhận kết nối AWS, kết nối S3 và nạp cấu hình Restic thành công.

## Kịch bản và kết quả

| Bước | Cách thực hiện | Tiêu chí đạt | Kết quả thực tế | Thời gian |
| --- | --- | --- | --- | ---: |
| Backup | Sao lưu `data/sample_data` bằng CLI `backup.backup`, gắn tag riêng và dùng `--no-verify` để đo riêng thao tác sao lưu. | Mã thoát `0` và tạo snapshot mang tag của lần chạy. | **Đạt.** Mã thoát `0`. Snapshot `ecdbc947` được lưu. Restic xử lý 7 tệp, tổng dung lượng nguồn 324,392 KiB. | 7,20 giây |
| Verify | Chạy CLI `verification.verify --no-notify` ngay sau khi backup. Module gọi `restic check --retry-lock 2m`. | Trạng thái `SUCCESS`, mã thoát `0` và kho không có lỗi cấu trúc. | **Đạt.** Restic kiểm tra 6/6 snapshot và báo `no errors were found`. | 8,18 giây |
| Restore | Gọi `restore_directory()` để lấy lại `sample_data` từ snapshot `ecdbc947` vào thư mục tạm. Sau đó gọi `verify_restored_integrity()` để đối chiếu với thư mục nguồn. | Khôi phục thành công và SHA-256 khớp cho toàn bộ tệp được khôi phục. | **Đạt.** Khôi phục 7 tệp, SHA-256 khớp 7/7. | 11,26 giây |

## Cách đo thời gian

- **Backup và Verify.** Dùng `System.Diagnostics.Stopwatch` của PowerShell để đo từ trước khi gọi lệnh Python đến khi lệnh kết thúc. Restic hiển thị riêng thời gian xử lý dữ liệu nguồn là 5 giây và module Verify báo riêng 7,89 giây.
- **Restore.** Dùng `time.perf_counter()` của Python để đo lời gọi `restore_directory()`. Đối chiếu SHA-256 diễn ra sau khi dừng đồng hồ.
- **Tổng thời gian của ba phép đo là 26,64 giây.** Con số này là tổng thời gian ghi nhận từng bước. Thời gian chuẩn bị môi trường, khoảng nghỉ giữa các bước và thời gian đối chiếu SHA-256 nằm ngoài ba phép đo.

## Trích kết quả từ terminal

```text
processed 7 files, 324.392 KiB in 0:05
snapshot ecdbc947 saved
BACKUP: exit=0 | seconds=7.20

6 / 6 snapshots
no errors were found
VERIFY: exit=0 | seconds=8.18

RESTORE: SUCCESS | seconds=11.26
Restored files: 7
SHA-256: 7/7 matched
```

Kịch bản sử dụng chế độ Verify kiểm tra cấu trúc kho. Việc đối chiếu SHA-256 áp dụng cho 7 tệp của snapshot được khôi phục. Gửi SNS được tắt trong lần kiểm thử này.
