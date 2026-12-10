"""Điểm vào cho chức năng sao lưu thư mục lên S3 bằng Restic.

Tuần 1 chỉ tạo khung module; phần thực thi sẽ được bổ sung và kiểm thử ở tuần sau.
"""

from pathlib import Path


def backup_directory(source: Path) -> str:
    """Sao lưu thư mục nguồn và trả về mã snapshot sau khi triển khai.

    TODO: kiểm tra đường dẫn, gọi Restic và ghi nhận kết quả sao lưu.
    """
    raise NotImplementedError("Chức năng sao lưu sẽ được triển khai ở giai đoạn tiếp theo.")
