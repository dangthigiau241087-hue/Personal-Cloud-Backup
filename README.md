# Personal Cloud Backup

Đồ án môn Điện toán đám mây dùng Python và Restic để sao lưu dữ liệu lên Amazon S3. Chương trình hỗ trợ xem snapshot, kiểm tra kho, khôi phục tệp hoặc thư mục, gửi thông báo qua Amazon SNS và sao lưu theo lịch trên Windows.

## Thành viên

| Thành viên | Phụ trách |
|---|---|
| Trần Đặng Thị Kim Cương (24110173) | Backup, Snapshot, S3, Scheduler, Lifecycle và chi phí |
| Lê Nguyễn Thanh Hiền (24110210) | Restore, Verify, SNS, credentials và bảo mật |

## Cài đặt trên Windows

Chuẩn bị Git, Python có lệnh `py`, Restic có trong `PATH` và một phiên AWS có quyền truy cập bucket S3. Dự án đã được kiểm thử trên Windows với Python 3.13 và Restic 0.20.0. Nếu chưa có Restic, cài bằng WinGet rồi mở lại PowerShell. [Hướng dẫn cài Restic](https://restic.readthedocs.io/en/stable/020_installation.html#windows)

```powershell
winget install --exact --id restic.restic
```

Nếu chưa có mã nguồn, lấy nhánh `develop` và mở thư mục vừa tải về.

```powershell
git clone --branch develop https://github.com/dangthigiau241087-hue/Personal-Cloud-Backup.git
Set-Location Personal-Cloud-Backup
```

Chạy các lệnh còn lại từ thư mục gốc dự án. Dòng cuối tạo bản cấu hình cục bộ khi tệp chưa tồn tại.

```powershell
py --version
restic version
py -m pip install -r requirements.txt
if (-not (Test-Path config.json)) { Copy-Item config.example.json config.json }
```

## Cấu hình AWS và kho Restic

### 1. Điền `config.json`

| Trường | Giá trị |
| --- | --- |
| `aws_region` | Vùng của bucket S3, ví dụ `us-east-1`. |
| `s3_bucket` | Tên bucket mà tài khoản AWS của bạn có quyền sử dụng. |
| `s3_prefix` | Vị trí của kho trong bucket, ví dụ `restic-repo`. Với kho đặt ngay ở cấp gốc bucket, điền chuỗi rỗng. |
| `restic_password` | Mật khẩu của kho Restic. Với kho đã tồn tại, dùng đúng mật khẩu đã đặt khi khởi tạo. |
| `sns_topic_arn` | ARN của SNS topic nếu dùng thông báo. Có thể để trống khi chưa dùng SNS. |

### 2. Nạp credentials của phiên AWS

Trong AWS Learner Lab, chọn **Start Lab**. Khi phiên sẵn sàng, vào **AWS Details → AWS CLI → Show** và sao chép khối `[default]` gồm Access Key ID, Secret Access Key và Session Token.

```powershell
py -X utf8 -m security.credentials --refresh
```

Dán khối credentials khi chương trình hỏi và nhấn Enter trên một dòng trống để lưu vào `~/.aws/credentials`. Kết quả mong đợi là `KẾT NỐI AWS THÀNH CÔNG`, `Kết nối S3 : OK` và đường dẫn kho đúng với cấu hình. Chạy lại `--refresh` khi đổi phiên hoặc gặp `ExpiredToken`. Nếu terminal đang giữ biến AWS của phiên cũ, mở PowerShell mới với profile `default` và kiểm tra lại.

```powershell
py -X utf8 -m security.credentials
```

### 3. Kết nối kho hiện có hoặc khởi tạo kho mới

Để dùng kho của nhóm, giữ đúng bucket, prefix và mật khẩu, rồi kiểm tra bằng `py -X utf8 -m backup.snapshot --list`.

Nếu thiết lập **kho mới**, tạo bucket S3 trước và chọn một prefix trống mà bạn có quyền ghi. Khối lệnh dưới đây nạp cấu hình của dự án và chạy `restic init` một lần cho kho mới. [Hướng dẫn khởi tạo kho S3 của Restic](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html#amazon-s3)

```powershell
@'
import subprocess

from security.credentials import load_and_verify_environment

load_and_verify_environment()
raise SystemExit(subprocess.call(["restic", "init"]))
'@ | py -X utf8 -
```

## Sử dụng chương trình

Các ví dụ dùng thư mục mẫu `data/sample_data` có sẵn trong dự án. Sao lưu thật ghi dữ liệu lên S3 và có thể phát sinh phí.

### 1. Sao lưu và xem snapshot

```powershell
$backupTag = "demo-$(Get-Date -Format yyyyMMdd-HHmmss)"
py -X utf8 -m backup.backup data/sample_data --tag $backupTag --no-verify
py -X utf8 -m backup.snapshot --list
```

Ghi lại Short ID ở dòng `snapshot <ID> saved`. Dùng tag để nhận ra snapshot trong bảng. Thay `ID_VUA_TAO` bằng ID vừa ghi để xem chi tiết.

```powershell
py -X utf8 -m backup.snapshot --show ID_VUA_TAO
```

Backup mặc định chạy Verify sau khi sao lưu. Ví dụ này dùng `--no-verify` để chạy bước kiểm tra riêng. Trong S3 Console, có thể đối chiếu ID tại `<s3_prefix>/snapshots/`. Để xem danh sách tệp gốc của snapshot, dùng chế độ khôi phục một tệp ở bước 3.

### 2. Kiểm tra kho

```powershell
py -X utf8 -m verification.verify --no-notify
```

Lệnh mặc định kiểm tra cấu trúc kho và các snapshot. Khi đạt, terminal hiển thị `SUCCESS (exit code: 0)` và `no errors were found`. Thêm `--read-data` để đọc và kiểm tra toàn bộ dữ liệu trong kho, hoặc dùng `--read-data-subset 10%` để kiểm tra một phần. Chọn tối đa một trong hai chế độ đọc dữ liệu. Bỏ `--no-notify` nếu đã cấu hình SNS và muốn nhận cảnh báo khi Verify thất bại.

### 3. Khôi phục tệp hoặc thư mục

```powershell
py -X utf8 -m restore.restore
```

1. Chọn Short ID của snapshot cần khôi phục.
2. Nhập `1` để khôi phục một tệp hoặc `2` để khôi phục một thư mục.
3. Nhập `n` nếu chưa cấu hình SNS, hoặc `y` nếu muốn gửi thông báo.
4. Chọn tên từ danh sách trong snapshot. Với dữ liệu mẫu, nhập `backup_test_notes.txt` ở chế độ 1 hoặc `sample_data` ở chế độ 2.

Quá trình khôi phục ghi kết quả vào `restored_data/single_file/` hoặc `restored_data/directory/`. Terminal hiển thị đường dẫn chính xác. Khi tìm được bản nguồn tương ứng trên máy, chương trình hiển thị kết quả đối chiếu SHA-256. Giữ dữ liệu mẫu như lúc sao lưu nếu muốn kiểm tra kết quả khớp.

### 4. Thử thông báo SNS

Để nhận email, tạo hoặc sử dụng SNS topic trong vùng đã cấu hình, xác nhận đăng ký email và bảo đảm tài khoản AWS có quyền `sns:Publish` vào topic. Điền ARN vào `sns_topic_arn` rồi chạy lệnh thử.

```powershell
py -X utf8 -m notification.notification
```

`Message ID` cho biết SNS đã nhận yêu cầu publish. Mở hộp thư đăng ký để kiểm tra email. Khi đã thử thành công, chọn `y` ở bước Restore để gửi thông báo cho lần khôi phục.

### 5. Sao lưu bằng Windows Task Scheduler

Chạy thử lệnh mà tác vụ sẽ dùng, rồi đọc nhật ký.

```powershell
py -X utf8 -m backup.scheduler --source data/sample_data
Get-Content -Encoding utf8 reports/backup_log.txt -Tail 3
```

Trong **Task Scheduler Library**, chọn **Create Basic Task…**, đặt tên, chọn lịch ở **Trigger**, rồi chọn **Start a program**. Điền các trường sau.

| Trường | Giá trị |
| --- | --- |
| **Program/script** | Đường dẫn đầy đủ tới `py.exe`, tìm bằng `where.exe py`. |
| **Add arguments** | `-X utf8 -m backup.scheduler --source data/sample_data` |
| **Start in** | Đường dẫn tuyệt đối tới thư mục gốc dự án. |

Chạy task bằng tài khoản Windows đã nạp AWS credentials và tìm được Restic trong `PATH`. Có thể chọn **Run** để thử ngay. Trong log, tìm dòng mới `THÀNH CÔNG [OK]` và `snapshot <ID> saved`. Nếu AWS Learner Lab đã hết phiên, làm mới credentials trước khi chạy lại.

## Kiểm thử và xử lý lỗi

Chạy kiểm thử tự động từ thư mục gốc. Các bài kiểm thử hiện có không gọi AWS.

```powershell
py -X utf8 -m unittest discover -s tests -v
```

Kết quả mong đợi là `Ran 9 tests` và `OK`. Bộ test có thể in một dòng lỗi giả lập của Scheduler để kiểm tra cách xử lý thất bại. Dựa vào kết quả tổng kết của `unittest` để xác định các test đã đạt.

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| `No module named backup.` | Chạy từ thư mục gốc và viết `backup.snapshot` liền nhau. |
| `restic` không được nhận diện | Mở PowerShell mới sau khi cài và kiểm tra `restic version`. |
| `ExpiredToken` hoặc thiếu credentials | Mở phiên Learner Lab, lấy đủ ba trường và chạy `security.credentials --refresh`. |
| Kho không tìm thấy hoặc sai mật khẩu | Đối chiếu vùng, bucket, prefix và mật khẩu trong `config.json` với kho muốn dùng. |
| Task chạy nhưng log chưa có dòng mới | Kiểm tra **Last Run Result**, **Start in** và tài khoản Windows chạy task. |

## Bảo mật và tài liệu

Giữ `config.json`, AWS credentials và mật khẩu Restic ở máy cục bộ. Rà soát log và ảnh minh chứng để loại thông tin nhạy cảm trước khi đưa lên GitHub.

- [Tài liệu và báo cáo theo tuần](docs/README.md)
- [Kết quả kiểm thử Backup, Verify và Restore](evidence/ket-qua-kiem-thu-backup-verify-restore.md)
