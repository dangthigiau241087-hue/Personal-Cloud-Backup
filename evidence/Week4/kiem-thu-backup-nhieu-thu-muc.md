# Tuần 4 – Kiểm thử sao lưu nhiều thư mục và nhiều lần liên tiếp

## Môi trường và phạm vi

- Ngày thực hiện: 31/12/2026, giờ Việt Nam (UTC+07:00).
- Người thực hiện: Trần Đặng Thị Kim Cương.
- Nhánh: `cuong/tuan4`; máy: `DESKTOP-2KGMQLK`; terminal: PowerShell.
- Bucket: `personal-cloud-backup-24110173`; Region: `us-east-1`; prefix: `restic-repo/`.
- Nguồn dữ liệu: `data/sample_data` và `data/week4_extra`.
- Ba lượt dùng `--no-verify` để kiểm thử riêng Backup.

Nguồn minh chứng: kết quả terminal do người thực hiện cung cấp và các bản ghi tương ứng trong [nhật ký Backup](../../reports/backup_log.txt). Bucket, Region và prefix được đối chiếu với cấu hình cục bộ; thông tin xác thực và mật khẩu không được chép vào tài liệu này.

## Kịch bản và snapshot

| Lượt | Thao tác | Tag | Snapshot | Parent |
| --- | --- | --- | --- | --- |
| 1 | Sao lưu `data/sample_data` | `week4-task1-dir1` | `677df43e` | `9483baca` |
| 2 | Sao lưu `data/week4_extra`, chứa một tệp TXT 36 byte | `week4-task1-dir2` | `dccaee4a` | Không tìm thấy parent cho lần sao lưu này |
| 3 | Nối thêm một dòng vào `note_w4.txt`, tăng tệp lên 81 byte, rồi sao lưu lại `data/week4_extra` | `week4-task1-dir2-delta` | `7ee74bb2` | `dccaee4a` |

Thư mục phụ sử dụng [note_w4.txt](../../data/week4_extra/note_w4.txt). Kịch bản kiểm thử sao lưu lần lượt hai thư mục nguồn bằng các lệnh riêng.

| Lượt | Thời điểm snapshot | Thời điểm ghi log `THÀNH CÔNG [OK]` |
| --- | --- | --- |
| 1 | 31/12/2026 19:31:56 +07:00 | 31/12/2026 19:32:03 +07:00 |
| 2 | 31/12/2026 19:33:36 +07:00 | 31/12/2026 19:33:41 +07:00 |
| 3 | 31/12/2026 19:33:48 +07:00 | 31/12/2026 19:33:55 +07:00 |

## Dung lượng và thời gian Restic báo cáo

| Lượt | Tệp mới / thay đổi / giữ nguyên | `processed` | `Added` | `stored` | Thời gian Restic |
| --- | --- | --- | --- | --- | --- |
| 1 | 2 / 1 / 4 | 7 tệp, 324.392 KiB | 333.199 KiB | 10.183 KiB | `0:05` |
| 2 | 1 / 0 / 0 | 1 tệp, 36 B | 4.562 KiB | 3.201 KiB | `0:05` |
| 3 | 0 / 1 / 0 | 1 tệp, 81 B | 4.601 KiB | 3.245 KiB | `0:05` |

`processed` là tổng dung lượng tệp được Restic thống kê trong lượt sao lưu. `Added` và `stored` là hai số liệu riêng do Restic báo cáo; chúng không tương đương tổng dung lượng S3. Các giá trị trong bảng được giữ nguyên theo đơn vị hiển thị của Restic.

`TotalSeconds` đo bằng PowerShell và mã thoát của từng lệnh chưa có trong phần terminal được cung cấp. Có thể bổ sung từ kết quả gốc còn lưu trong terminal hoặc ảnh chụp. Không suy ra hai chỉ số này từ thời gian snapshot, thời điểm ghi log hoặc thời gian `0:05` của Restic.

## Đối chiếu lịch sử, parent và log

Các lệnh đối chiếu đã chạy:

```powershell
py -X utf8 -m backup.snapshot --list | Select-String "SHORT ID|week4-task1"
py -X utf8 -m backup.snapshot --show 7ee74bb2
Get-Content -Encoding UTF8 reports/backup_log.txt -Tail 3
```

Danh sách trả về ba snapshot cùng các tag tương ứng ở bảng trên. Kết quả xem chi tiết snapshot lượt 3:

```text
ID       : 7ee74bb27c90330abd5b5aca45aaaf93c919fac648494de5345acf35958b0b24
TIME     : 2026-12-31T19:33:48.5245158+07:00
HOSTNAME : DESKTOP-2KGMQLK
PATH     : D:\ĐIỆN TOÁN ĐÁM MÂY\Personal-Cloud-Backup\data\week4_extra
TAG      : week4-task1-dir2-delta
PARENT   : dccaee4a1700006273e70f5d41dcf7bf177c93bdda3fa256491e0a27609af3fe
```

Parent của lượt 3 có tiền tố trùng ID lượt 2. Nhật ký ghi nhận cả ba lượt với `THÀNH CÔNG [OK]`, đúng đường dẫn nguồn và snapshot tương ứng. Ba bản ghi được đối chiếu không chứa thông tin xác thực AWS hoặc mật khẩu Restic.

Phần liệt kê qua pipeline `Select-String` trong terminal được cung cấp có lỗi hiển thị dấu tiếng Việt ở đường dẫn. Kết quả `--show` và log UTF-8 hiển thị đúng đường dẫn; tài liệu ghi đường dẫn theo hai nguồn này.

## Nhận xét

- Đã ghi nhận ba lượt sao lưu trên hai thư mục nguồn, tạo ba snapshot có tag riêng và ghi nhật ký tự động.
- Sau khi thêm 45 byte vào tệp của thư mục phụ, Restic nhận diện một tệp thay đổi và sử dụng snapshot lượt 2 làm parent cho lượt 3.
- `stored` của lượt 3 là 3.245 KiB, lớn hơn 3.201 KiB ở lượt 2. Kịch bản này chứng minh việc nhận diện thay đổi và liên kết parent; chưa định lượng mức tiết kiệm dung lượng nhờ loại bỏ dữ liệu trùng lặp.
- Phạm vi minh chứng là Backup, lịch sử snapshot và parent. Verify, Restore, SNS và tổng dung lượng tính phí S3 nằm ngoài lần kiểm thử này.
