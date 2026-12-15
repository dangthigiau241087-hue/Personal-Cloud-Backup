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

## Chạy và kiểm thử (Git Bash)

Mở Git Bash tại thư mục gốc dự án.

### 1. Chuẩn bị một lần

```bash
py -m pip install -r requirements.txt
test -f config.json || cp config.example.json config.json
```

Restic CLI cần được cài riêng và có trong `PATH` (`restic version` để kiểm tra); `pip install` không cài Restic. Repository của dự án đã được khởi tạo, không chạy `restic init` lại. Giữ region, bucket và prefix trong `config.json` khớp với repository.

AWS credentials Learner Lab phải còn hạn. Có thể đặt chúng trong `~/.aws/credentials`; nếu dùng cách đó thì bỏ qua ba dòng export AWS bên dưới. Nếu chưa lưu vào file, export trong cùng cửa sổ Git Bash (thay placeholder bằng giá trị thật, không chạy nguyên placeholder):

```bash
export AWS_ACCESS_KEY_ID="<access-key-id>"
export AWS_SECRET_ACCESS_KEY="<secret-access-key>"
export AWS_SESSION_TOKEN="<session-token>"
```

Các lệnh Python tự đọc region, bucket, prefix và password từ `config.json`, rồi dựng repository URL. Vì vậy không cần export `AWS_DEFAULT_REGION`, `RESTIC_REPOSITORY` hoặc `RESTIC_PASSWORD`. Chỉ cần AWS credentials còn hạn, qua biến môi trường hoặc `~/.aws/credentials`. AWS keys/session token/password là bí mật; không commit, gửi chat hay chụp màn hình chúng.

### 2. Test tự động (không kết nối AWS)

```bash
py -m py_compile backup/backup.py backup/snapshot.py
py -m unittest discover -s tests -p 'test_backup_snapshot.py' -v
```

Kết quả mong đợi: `Ran 7 tests` và `OK`.

### 3. Test thật Backup và Snapshot trên S3

Dùng thư mục dữ liệu mẫu, không chứa dữ liệu cá nhân:

```bash
py -m backup.backup data/sample_data
py -m backup.snapshot --list
```

Backup thành công sẽ in kết quả Restic lưu snapshot; lệnh thứ hai phải hiện snapshot vừa tạo. Không cần chạy lệnh Restic trực tiếp để kiểm tra hai task này.

Backup thật ghi dữ liệu lên S3 và có thể phát sinh phí. Nếu AWS credentials hết hạn, cập nhật lại từ Learner Lab rồi chạy lại test thật.

## An toàn thông tin

Repo này công khai. Không đưa lên GitHub AWS access key, secret key, session token, mật khẩu Restic, dữ liệu cá nhân, bản sao lưu thật hoặc log chưa rà soát. Khi thử nghiệm, chỉ dùng dữ liệu không nhạy cảm và che thông tin nhạy cảm trong ảnh minh chứng.

## Báo cáo và tiến độ

Xem [docs/README.md](docs/README.md) để biết cách sắp xếp báo cáo tuần, worklog và minh chứng.
