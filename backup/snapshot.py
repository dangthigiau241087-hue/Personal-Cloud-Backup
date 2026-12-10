"""Khung quản lý snapshot Restic cho dữ liệu đã sao lưu."""


def list_snapshots() -> list[dict[str, str]]:
    """Trả về danh sách snapshot sau khi tích hợp Restic.

    TODO: gọi lệnh Restic snapshots và chuẩn hóa kết quả.
    """
    raise NotImplementedError("Quản lý snapshot sẽ được triển khai sau.")
