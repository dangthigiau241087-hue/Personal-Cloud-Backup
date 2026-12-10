# Báo cáo tuần và minh chứng

Thư mục này lưu báo cáo tiến độ và minh chứng của đồ án Hệ thống sao lưu dữ liệu máy tính cá nhân lên S3.

## Cách tổ chức

Mỗi tuần có một thư mục riêng. Báo cáo Word đã bao gồm worklog nên không cần tạo worklog thành file riêng.

```text
docs/
├── week-01/
│   ├── Bao-cao-tuan-01.docx
│   └── images/
├── week-02/
│   ├── Bao-cao-tuan-02.docx
│   └── images/
├── week-03/
└── week-04/
```

Trong mỗi thư mục tuần, lưu báo cáo Word và các ảnh/minh chứng liên quan. Đặt tên file rõ ràng, ví dụ **Bao-cao-tuan-01.docx**, **s3-versioning.png**, **backup-success.png**.

## Tải báo cáo Word lên GitHub

1. Mở repo và vào thư mục **docs/**.
2. Chọn **Add file → Upload files**.
3. Kéo thả báo cáo DOCX và các minh chứng của tuần vào trang tải lên.
4. Để lưu trong thư mục tuần, dùng đường dẫn như **week-01/Bao-cao-tuan-01.docx** và **week-01/images/s3-versioning.png**; hoặc vào thư mục tuần trước rồi chọn **Add file → Upload files**.
5. Ghi commit message, ví dụ **docs: add week 1 report and evidence**, rồi chọn **Commit changes**.
6. Mở lại thư mục tuần để xác nhận các file nằm đúng chỗ.

Nếu thư mục tuần chưa có, tạo file đầu tiên bằng **Add file → Create new file**, nhập đường dẫn **docs/week-01/README.md**, ghi mô tả ngắn, rồi commit. Sau đó tải báo cáo và minh chứng vào thư mục đó.

## Ghi chú tiến độ

Bảng worklog đã nằm trong báo cáo tuần, vì vậy không cần lặp lại trong file Markdown riêng. Hãy ghi rõ trong báo cáo công việc của **Trần Đặng Thị Kim Cương (24110173)** và **Lê Nguyễn Thanh Hiền (24110210)**, kết quả, thời lượng, vướng mắc và kế hoạch tuần sau.

## An toàn thông tin

Repo đang công khai. Trước khi tải báo cáo và ảnh, rà soát và che access key, secret key, session token, mật khẩu Restic, email cá nhân, dữ liệu cá nhân và thông tin tài khoản AWS không cần công khai. Không tải dữ liệu backup thật hoặc log chưa kiểm tra lên repo.
