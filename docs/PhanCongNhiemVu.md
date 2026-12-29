# Phân công nhiệm vụ thực hiện đề tài

- **Đề tài** — Hệ thống sao lưu dữ liệu máy tính cá nhân lên S3 với mã hóa và quản lý phiên bản
- **Môn học** — Điện toán đám mây
- **GVHD** — TS. Huỳnh Xuân Phụng
- **Mã môn học** — 261CLCO332779_01
- **GitHub** — [Personal-Cloud-Backup](https://github.com/dangthigiau241087-hue/Personal-Cloud-Backup)

| Họ và tên | MSSV | Chức vụ |
| --- | :---: | --- |
| Lê Nguyễn Thanh Hiền | 24110210 | Nhóm trưởng |
| Trần Đặng Thị Kim Cương | 24110173 | Thành viên |

## 1. Mục tiêu và phạm vi triển khai

Xây dựng công cụ sao lưu dữ liệu từ máy tính cá nhân lên Amazon S3 bằng Python và Restic. Dữ liệu được mã hóa, quản lý phiên bản và có thể khôi phục khi cần.

### Các chức năng chính

1. Sao lưu thư mục từ máy tính cá nhân lên S3.
2. Quản lý nhiều phiên bản sao lưu bằng Restic Snapshot.
3. Sử dụng S3 Versioning và SSE-KMS để bảo vệ dữ liệu.
4. Cấu hình Lifecycle để quản lý vòng đời lưu trữ.
5. Khôi phục phiên bản cũ của tệp và thư mục đã xóa.
6. Kiểm tra tính toàn vẹn dữ liệu sau mỗi lần sao lưu.
7. Gửi cảnh báo qua SNS khi xác minh sao lưu thất bại.
8. Làm mới AWS Temporary Credentials của Learner Lab.
9. Phân tích và so sánh chi phí lưu trữ trong một năm.

### Dịch vụ và công nghệ sử dụng

| Nhóm | Công nghệ |
| --- | --- |
| Lưu trữ | Amazon S3 |
| Mã hóa | AWS KMS, SSE-KMS |
| Quản lý phiên bản | S3 Versioning, Restic Snapshot |
| Lưu trữ dài hạn | S3 Glacier |
| Thông báo | Amazon SNS |
| Giám sát | Amazon CloudWatch |
| Công cụ sao lưu | Restic |
| Lập trình | Python, Boto3 |
| Môi trường | AWS Academy Learner Lab, Windows, VS Code |

## 2. Phân công vai trò

| Thành viên | Phụ trách chính | Trách nhiệm |
| --- | --- | --- |
| Trần Đặng Thị Kim Cương | Backup & Storage | Cấu hình S3, KMS, Versioning và Lifecycle. Lập trình Backup, quản lý Snapshot và phân tích chi phí. |
| Lê Nguyễn Thanh Hiền | Restore & Security | Cấu hình SNS và kiểm tra quyền AWS. Lập trình Restore, Verify và cảnh báo. Quản lý AWS Credentials. |

## 3. Tuần 1 — Tìm hiểu dịch vụ, thiết kế kiến trúc và dựng nền tảng

**Thời gian** — 04/12/2026 đến 11/12/2026.

**Mục tiêu** — Nắm được kiến trúc hệ thống và vai trò của các dịch vụ AWS, chuẩn bị môi trường lập trình và triển khai các tài nguyên AWS ban đầu.

### Trần Đặng Thị Kim Cương

| STT | Công việc | Thời lượng (giờ) |
| :---: | --- | ---: |
| 1 | Tìm hiểu Amazon S3 và các lớp lưu trữ. | 1,5 |
| 2 | Tìm hiểu S3 Versioning và cơ chế quản lý phiên bản. | 1 |
| 3 | Tìm hiểu AWS KMS và SSE-KMS. | 1 |
| 4 | Thiết kế cấu trúc S3 Bucket và phương án lưu trữ Restic Repository. | 1 |
| 5 | Tạo S3 Bucket trên AWS Learner Lab, chọn Region và gắn tag Project/Owner. | 1,5 |
| 6 | Cấu hình S3 Versioning và SSE-KMS. | 1,5 |
| 7 | Cài đặt Python, Boto3, AWS CLI và Restic. | 1 |
| 8 | Khởi tạo Git Repository và cấu trúc module Backup. | 0,5 |
| | **Tổng** | **9** |

### Lê Nguyễn Thanh Hiền

| STT | Công việc | Thời lượng (giờ) |
| :---: | --- | ---: |
| 1 | Tìm hiểu Restic và cơ chế sao lưu bằng Snapshot. | 1,5 |
| 2 | Tìm hiểu các lệnh Restic `init`, `backup`, `snapshots`, `restore` và `check`. | 1,5 |
| 3 | Tìm hiểu Amazon SNS và CloudWatch. | 1 |
| 4 | Tìm hiểu cơ chế AWS Temporary Credentials của Learner Lab. | 1 |
| 5 | Cài đặt Python, VS Code, Boto3, Restic và Git. | 1 |
| 6 | Kiểm tra LabRole và các quyền S3, KMS, SNS được cấp. | 1 |
| 7 | Viết chương trình Python kiểm tra AWS Credentials bằng Boto3. | 1 |
| 8 | Thiết kế cấu trúc các module Restore, Verify và Notification. | 0,5 |
| 9 | Vẽ sơ đồ kiến trúc tổng thể và luồng sao lưu, khôi phục. | 0,5 |
| 10 | Ước tính chi phí dự án trên AWS trước khi triển khai. | 1 |
| | **Tổng** | **10** |

## 4. Tuần 2 — Triển khai lưu trữ, sao lưu và khôi phục

### Trần Đặng Thị Kim Cương

| STT | Hạng mục | Công việc | Thời lượng (giờ) |
| :---: | --- | --- | ---: |
| 1 | S3 Storage | Kiểm tra cấu hình Bucket, Versioning và SSE-KMS. | 1 |
| 2 | S3 Lifecycle | Nghiên cứu và cấu hình Lifecycle Rule cho dữ liệu lưu trữ. | 2 |
| 3 | Restic Repository | Khởi tạo Restic Repository trên S3 bằng cấu hình tương thích. | 1 |
| 4 | Backup | Xây dựng module `backup.py` để sao lưu thư mục từ máy tính lên S3. | 2 |
| 5 | Snapshot | Xây dựng chức năng tạo và liệt kê các snapshot. | 1,5 |
| 6 | Scheduling | Thiết lập Windows Task Scheduler để tự động chạy chương trình Backup. | 1 |
| 7 | Kiểm thử | Kiểm tra dữ liệu sau khi sao lưu và ghi log. | 0,5 |
| | **Tổng** | | **9** |

### Lê Nguyễn Thanh Hiền

| STT | Hạng mục | Công việc | Thời lượng (giờ) |
| :---: | --- | --- | ---: |
| 1 | Bảo mật và cấu hình | Xây dựng quy trình nạp và cập nhật AWS Temporary Credentials cùng cấu hình Restic bằng biến môi trường. | 1 |
| 2 | Amazon SNS | Tạo SNS Topic và Email Subscription trên AWS. Viết hàm gửi thông báo bằng Boto3. | 1 |
| 3 | Amazon SNS | Xác nhận đăng ký email và kiểm tra gửi thông báo thử nghiệm. | 0,5 |
| 4 | Restore | Xây dựng khung module `restore/restore.py` để gọi Restic qua Python. | 1,5 |
| 5 | Restore | Xây dựng chức năng xem danh sách snapshot bằng `restic snapshots` và chọn phiên bản cần khôi phục. | 1,5 |
| 6 | Restore | Xây dựng chức năng khôi phục một tệp cụ thể. | 1 |
| 7 | Restore | Xây dựng chức năng khôi phục một thư mục cụ thể. | 1 |
| 8 | Kiểm thử và nghiệm thu | Kiểm thử khôi phục dữ liệu, gửi thông báo SNS và đối chiếu tính toàn vẹn. | 0,5 |
| | **Tổng** | | **8** |

## 5. Tuần 3 — Hoàn thiện chức năng và kiểm thử

### Trần Đặng Thị Kim Cương

| STT | Hạng mục | Công việc | Thời lượng (giờ) |
| :---: | --- | --- | ---: |
| 1 | Backup | Hoàn thiện chức năng Backup và xử lý các trường hợp lỗi khi sao lưu. | 1,5 |
| 2 | Snapshot | Hoàn thiện quản lý Snapshot và kiểm tra lịch sử sao lưu. | 1 |
| 3 | S3 Versioning | Kiểm tra khả năng lưu giữ các phiên bản đối tượng trên S3. | 1 |
| 4 | KMS | Kiểm tra trạng thái mã hóa SSE-KMS của dữ liệu trên S3. | 1 |
| 5 | Lifecycle | Kiểm tra chính sách chuyển lớp lưu trữ và điều kiện lưu trữ Glacier. | 1,5 |
| 6 | Phân tích chi phí | Xây dựng bảng tính chi phí S3 Standard, Intelligent-Tiering và Glacier trong một năm. | 2 |
| 7 | Kiểm thử | Kiểm tra dung lượng và thời gian thực hiện Backup. | 1 |
| | **Tổng** | | **9** |

### Lê Nguyễn Thanh Hiền

| STT | Hạng mục | Công việc | Thời lượng (giờ) |
| :---: | --- | --- | ---: |
| 1 | Verify | Xây dựng module `verify.py` sử dụng `restic check` để kiểm tra kho. | 1,5 |
| 2 | Verify | Tích hợp kiểm tra tự động sau mỗi lần Backup. | 1 |
| 3 | Verify | Bổ sung chế độ kiểm tra định kỳ bằng cách đọc toàn bộ dữ liệu với `restic check --read-data`. | 1 |
| 4 | SNS | Xây dựng module `notification.py` để gửi cảnh báo khi Verify thất bại. | 1,5 |
| 5 | Credentials | Hoàn thiện quy trình làm mới AWS Temporary Credentials khi hết hạn. | 1 |
| 6 | Restore | Kiểm thử khôi phục phiên bản cũ của một tệp. | 1 |
| 7 | Restore | Kiểm thử khôi phục một thư mục đã bị xóa. | 1 |
| 8 | Logging | Ghi nhận kết quả và thời gian thực hiện Backup, Verify và Restore. | 1 |
| | **Tổng** | | **9** |

## 6. Tuần 4 — Kiểm thử cuối, hoàn thiện báo cáo và chuẩn bị bảo vệ

**Mục tiêu** — Hoàn thiện sản phẩm, kiểm tra các chức năng trên AWS Learner Lab, thu thập minh chứng, viết báo cáo và chuẩn bị bảo vệ.

### Trần Đặng Thị Kim Cương

| STT | Hạng mục | Công việc | Thời lượng (giờ) |
| :---: | --- | --- | ---: |
| 1 | Kiểm thử Backup | Kiểm thử sao lưu nhiều thư mục và nhiều lần liên tiếp. | 1,5 |
| 2 | Kiểm thử S3 | Kiểm tra Versioning và trạng thái SSE-KMS. | 1 |
| 3 | Kiểm thử Lifecycle | Kiểm tra các quy tắc chuyển lớp lưu trữ. | 1 |
| 4 | Phân tích chi phí | Hoàn thiện bảng so sánh chi phí ba lớp lưu trữ trong một năm. | 1,5 |
| 5 | Tài nguyên AWS | Rà soát tài nguyên, Region, LabRole và tag Project/Owner. | 1 |
| 6 | Báo cáo và minh chứng | Viết báo cáo về kiến trúc, S3, KMS, Versioning, Lifecycle, Backup, Snapshot và chi phí. Tổng hợp ảnh cấu hình, kết quả chạy Backup, danh sách snapshot và minh chứng phân tích chi phí. | 2,5 |
| 7 | Git | Hoàn thiện và cập nhật module Backup và tài liệu phân tích chi phí lên GitHub. | 0,5 |
| | **Tổng** | | **9** |

### Lê Nguyễn Thanh Hiền

| STT | Hạng mục | Công việc | Thời lượng (giờ) |
| :---: | --- | --- | ---: |
| 1 | Kiểm thử Restore | Kiểm thử khôi phục phiên bản cũ và thư mục đã xóa. | 1,5 |
| 2 | Kiểm thử Verify | Kiểm tra trường hợp Verify thành công và thất bại. | 1 |
| 3 | Kiểm thử SNS | Kiểm tra email cảnh báo khi Verify thất bại. | 0,5 |
| 4 | Credentials | Kiểm thử làm mới credentials khi thông tin xác thực hết hạn. | 1 |
| 5 | Báo cáo và minh chứng | Viết báo cáo về SNS, quyền AWS, Restore, Verify (`restic check`, `--read-data`), cảnh báo lỗi, quản lý Credentials và thời gian kiểm thử. Tổng hợp ảnh hoặc log AWS CLI, kiểm tra quyền, làm mới Credentials, email SNS, log Verify và kết quả đối chiếu SHA-256 sau khi Restore. | 2,5 |
| 6 | Video Demo | Quay video demo hệ thống tối đa 10 phút. | 1,5 |
| 7 | Git và README | Hoàn thiện hướng dẫn cài đặt và sử dụng chương trình. | 1 |
| | **Tổng** | | **9** |

## 7. Tổng hợp thời lượng

| Tuần | Trần Đặng Thị Kim Cương (giờ) | Lê Nguyễn Thanh Hiền (giờ) | Cả nhóm (giờ) |
| --- | ---: | ---: | ---: |
| Tuần 1 | 9 | 10 | 19 |
| Tuần 2 | 9 | 8 | 17 |
| Tuần 3 | 9 | 9 | 18 |
| Tuần 4 | 9 | 9 | 18 |
| **Tổng** | **36** | **36** | **72** |
