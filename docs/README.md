# Báo cáo tuần và minh chứng

Thư mục này lưu báo cáo tiến độ của đồ án Hệ thống sao lưu dữ liệu máy tính cá nhân lên S3.

## Cách tổ chức

Tạo thư mục cho từng tuần và đặt tên file rõ ràng:

```text
docs/
├── week-01/
│   ├── Bao-cao-tuan-01.docx
│   ├── worklog-SV1.md
│   ├── worklog-SV2.md
│   └── images/
├── week-02/
├── week-03/
└── week-04/
```

Tên file nên có tuần, loại tài liệu và người thực hiện, ví dụ: **Bao-cao-tuan-01.docx**, **worklog-SV1.md**, **s3-versioning-SV1.png**.

## Tải báo cáo Word lên GitHub

1. Mở trang repo, chọn **Add file → Upload files**.
2. Kéo thả file DOCX (và ảnh minh chứng đã rà soát) vào vùng tải lên.
3. Nếu cần lưu theo tuần, nhập đường dẫn ở ô tên file, ví dụ **docs/week-01/Bao-cao-tuan-01.docx**. Có thể tạo thư mục trong tên đường dẫn.
4. Viết commit message, ví dụ **docs: add week 1 report and evidence**.
5. Chọn **Commit changes**. Kiểm tra file đã xuất hiện trong đúng thư mục.

Có thể tải file trực tiếp từ thư mục **docs/week-01/** bằng **Add file → Upload files** để không phải nhập lại đường dẫn.

## Ghi chú tiến độ

Nên giữ worklog ngắn dạng Markdown để thầy đọc ngay trên GitHub. Mỗi thành viên cập nhật riêng theo mẫu:

| Ngày | Công việc được giao | Việc đã làm / kết quả | Thời lượng | Minh chứng hoặc commit |
|---|---|---|---:|---|
| YYYY-MM-DD |  |  |  |  |

Ghi rõ phần việc của SV1 hoặc SV2, kết quả đạt được, vấn đề còn vướng và việc dự kiến tiếp theo. Không ghi credentials hoặc thông tin cá nhân.

## Lưu ý cho repo Public

Trước khi tải lên, rà soát tài liệu và ảnh chụp màn hình. Che AWS Account ID nếu giảng viên không yêu cầu công khai, email cá nhân, access key, secret key, session token, mật khẩu Restic, đường dẫn/thông tin riêng tư và dữ liệu người dùng. Không tải thư mục backup thật hoặc dữ liệu máy tính cá nhân lên repo. Không commit log chưa kiểm tra.

Báo cáo Word phù hợp khi cần giữ định dạng nộp chính thức; Markdown phù hợp cho worklog và ghi chú kỹ thuật. Dùng cả hai loại sẽ dễ đọc và có đủ tài liệu nộp.
