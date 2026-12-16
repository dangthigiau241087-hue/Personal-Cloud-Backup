# Personal Cloud Backup

Đồ án môn Điện toán đám mây: sao lưu dữ liệu lên Amazon S3 bằng Python và Restic, quản lý Snapshot, khôi phục và kiểm tra tính toàn vẹn.

## Thành viên

| Thành viên | Phụ trách |
|---|---|
| Trần Đặng Thị Kim Cương (24110173) | Backup, Snapshot, S3, Scheduler, Lifecycle và chi phí |
| Lê Nguyễn Thanh Hiền (24110210) | Restore, Verify, SNS, credentials và bảo mật |

## Cài đặt và cấu hình (Git Bash)

Chạy tại thư mục gốc:

```bash
py -m pip install -r requirements.txt
test -f config.json || cp config.example.json config.json
restic version
```

Restic là chương trình CLI, cần cài riêng và có trong `PATH`. Điền `aws_region`, `s3_bucket`, `s3_prefix` và `restic_password` trong `config.json`. Mật khẩu phải khớp với repository đã khởi tạo; không chạy `restic init` lại.

AWS Learner Lab credentials phải còn hạn. Dùng một trong hai cách:

- Lưu Access Key ID, Secret Access Key và Session Token vào `~/.aws/credentials` dưới profile `[default]`.
- Hoặc export trong cùng cửa sổ Git Bash:

```bash
export AWS_ACCESS_KEY_ID="<access-key-id>"
export AWS_SECRET_ACCESS_KEY="<secret-access-key>"
export AWS_SESSION_TOKEN="<session-token>"
```

Thay placeholder bằng credentials thật. Các lệnh Python tự đọc region, bucket, prefix và Restic password từ `config.json`; không cần export `AWS_DEFAULT_REGION`, `RESTIC_REPOSITORY` hoặc `RESTIC_PASSWORD`.

## Kiểm thử

### Test tự động (không gọi AWS)

```bash
py -m py_compile backup/backup.py backup/snapshot.py backup/scheduler.py
py -m unittest discover -s tests -v
```

Kết quả mong đợi: `Ran 9 tests` và `OK`.

### Test thật trên S3

Dùng dữ liệu mẫu, không chứa dữ liệu cá nhân:

```bash
py -m backup.backup data/sample_data
py -m backup.snapshot --list
```

Snapshot mới phải xuất hiện trong danh sách. Để xem file đã lưu và kiểm tra repository:

```bash
restic -r s3:s3.us-east-1.amazonaws.com/personal-cloud-backup-24110173/restic-repo ls latest
restic -r s3:s3.us-east-1.amazonaws.com/personal-cloud-backup-24110173/restic-repo check
cat reports/backup_log.txt
```

Nếu Restic hỏi mật khẩu, nhập `restic_password` từ `config.json`. `restic check` thành công sẽ báo `no errors were found`. Các lệnh này dùng AWS credentials hiện có trong biến môi trường hoặc `~/.aws/credentials`.

### Windows Task Scheduler

Chạy thử chương trình và ghi log:

```bash
py -m backup.scheduler --source data/sample_data
```

Trong Task Scheduler, tạo Trigger theo lịch mong muốn và Action:

- **Program/script:** đường dẫn đầy đủ tới `py.exe` (tìm bằng `where.exe py`)
- **Arguments:** `-m backup.scheduler --source data/sample_data`
- **Start in:** thư mục gốc dự án

Task phải chạy dưới tài khoản Windows có `config.json` và AWS credentials hợp lệ. Biến export trong Git Bash không tự được chuyển sang Task Scheduler. Kết quả được ghi nối tiếp vào `reports/backup_log.txt`.

Backup thật ghi dữ liệu lên S3 và có thể phát sinh phí. Khi credentials Learner Lab hết hạn, cập nhật lại trước khi chạy.

## Bảo mật và tài liệu

Không commit `config.json`, AWS credentials, Restic password hoặc log chưa rà soát. Không đưa credentials vào ảnh chụp.

Báo cáo tuần và tài liệu dự án nằm trong [docs/](docs/README.md).
