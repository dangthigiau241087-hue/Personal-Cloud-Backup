# Báo cáo tuần và minh chứng

Lưu báo cáo, ghi chú công việc và ảnh minh chứng theo từng tuần. Worklog đã nằm trong báo cáo tuần nên không cần tạo file riêng.

```text
docs/
├── README.md
├── Week1/
│   ├── BaoCaoTienDoTuan1.docx
│   ├── KienTrucHeThong.drawio.png
│   └── UocTinhChiPhi.pdf
```

Tạo thư mục cho tuần tiếp theo khi cần. Đặt báo cáo và ảnh vào đúng thư mục tuần, với tên dễ hiểu, ví dụ `backup-success.png`.

Hướng dẫn chạy thử Backup nằm trong [README chính](../README.md).

## Bảo mật

Repository công khai: không lưu AWS access key, secret key, session token, mật khẩu Restic, dữ liệu cá nhân hoặc bản backup thật. Rà soát và che thông tin nhạy cảm trước khi tải báo cáo, ảnh hoặc log lên GitHub.
