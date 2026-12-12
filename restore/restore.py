import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

# Đảm bảo import được các module từ thư mục gốc dự án
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from security.credentials import load_and_verify_environment
from notification.notification import send_sns_notification

DEFAULT_RESTORE_DIR = BASE_DIR / "restored_data"


def check_restic_installed() -> str:
    """Kiểm tra công cụ Restic CLI đã được cài đặt và cấu hình PATH chưa."""
    restic_path = shutil.which("restic")
    if not restic_path:
        raise FileNotFoundError(
            "Không tìm thấy lệnh 'restic' trong hệ thống. "
            "Vui lòng kiểm tra lại cài đặt Restic và biến môi trường PATH."
        )
    return restic_path


def run_restic_command(args: List[str]) -> subprocess.CompletedProcess:
    """
    Hàm lõi gọi tiến trình Restic CLI qua subprocess với đầy đủ biến môi trường
    AWS & RESTIC đã được nạp từ security/credentials.py.
    """
    check_restic_installed()
    cmd = ["restic"] + args

    result = subprocess.run(
        cmd,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        error_detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"Lệnh Restic thất bại ({' '.join(cmd)}):\n{error_detail}")

    return result


def restore_snapshot(
    snapshot_id: str = "latest",
    target_dir: Optional[str] = None,
    include_paths: Optional[List[str]] = None,
    notify: bool = False,
) -> dict:
    """
    Khung hàm khôi phục dữ liệu từ kho lưu trữ Restic trên Amazon S3 về máy cục bộ.
    - snapshot_id: Mã định danh Snapshot (mặc định 'latest').
    - target_dir: Thư mục đích nhận dữ liệu khôi phục.
    - include_paths: Danh sách đường dẫn file/thư mục cụ thể cần lọc (mở rộng cho NV6, NV7).
    - notify: Gửi email thông báo qua Amazon SNS sau khi khôi phục.
    """
    # 1. Nạp biến môi trường và xác thực phiên AWS STS
    env_info = load_and_verify_environment()

    # 2. Chuẩn bị thư mục đích trên máy cá nhân
    destination = Path(target_dir) if target_dir else DEFAULT_RESTORE_DIR
    destination.mkdir(parents=True, exist_ok=True)

    # 3. Xây dựng câu lệnh restic restore
    restic_args = ["restore", snapshot_id, "--target", str(destination)]
    if include_paths:
        for item in include_paths:
            restic_args.extend(["--include", item])

    try:
        # 4. Thực thi tiến trình Restic
        proc = run_restic_command(restic_args)

        summary = {
            "status": "SUCCESS",
            "snapshot_id": snapshot_id,
            "target_dir": str(destination.resolve()),
            "repository": env_info["restic_repository"],
            "output": proc.stdout.strip(),
        }

        if notify:
            send_sns_notification(
                subject=f"[Cloud Backup] Khoi phuc du lieu thanh cong ({snapshot_id})",
                message=(
                    f"Trạng thái   : THÀNH CÔNG\n"
                    f"Snapshot ID  : {snapshot_id}\n"
                    f"Thư mục đích : {summary['target_dir']}\n"
                    f"Chi tiết     :\n{summary['output']}"
                ),
            )
        return summary

    except Exception as exc:
        if notify:
            try:
                send_sns_notification(
                    subject=f"[Cloud Backup] CANH BAO: Loi khoi phuc du lieu ({snapshot_id})",
                    message=f"Quá trình khôi phục Snapshot '{snapshot_id}' gặp lỗi:\n{exc}",
                )
            except Exception:
                pass
        raise


if __name__ == "__main__":
    print("=== KIỂM TRA KHUNG MODULE RESTORE (RESTIC + PYTHON) ===")
    try:
        restic_bin = check_restic_installed()
        ver_proc = run_restic_command(["version"])
        env_data = load_and_verify_environment()

        print(f"[OK] Đường dẫn Restic : {restic_bin}")
        print(f"[OK] Phiên bản Restic : {ver_proc.stdout.strip()}")
        print(f"[OK] Tài khoản AWS    : {env_data['account_id']} ({env_data['region']})")
        print(f"[OK] Kho lưu trữ S3   : {env_data['restic_repository']}")
        print(f"[OK] Thư mục đích mặc định: {DEFAULT_RESTORE_DIR}")
        print("[OK] Khung module restore/restore.py đã sẵn sàng tích hợp các chức năng khôi phục!")
    except Exception as e:
        print(f"[LỖI KHỞI TẠO] {e}")