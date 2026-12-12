import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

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


def list_snapshots() -> List[Dict]:
    """
    Truy vấn danh sách toàn bộ Snapshot hiện có trên kho lưu trữ S3
    bằng lệnh 'restic snapshots --json' và chuẩn hóa dữ liệu trả về.
    """
    load_and_verify_environment()
    try:
        proc = run_restic_command(["snapshots", "--json"])
    except RuntimeError as exc:
        err_msg = str(exc)
        if "unable to open config file" in err_msg or "Is there a repository" in err_msg:
            raise RuntimeError(
                "Kho lưu trữ Restic trên S3 chưa được khởi tạo (chưa chạy 'restic init')."
            ) from exc
        raise

    raw_data = json.loads(proc.stdout) or []
    snapshots: List[Dict] = []

    for item in raw_data:
        raw_time = item.get("time", "")
        formatted_time = raw_time[:19].replace("T", " ") if len(raw_time) >= 19 else raw_time
        snapshots.append(
            {
                "id": item.get("id", ""),
                "short_id": item.get("short_id", item.get("id", "")[:8]),
                "time": formatted_time,
                "hostname": item.get("hostname", "unknown"),
                "paths": item.get("paths", []),
                "tags": item.get("tags", []),
            }
        )

    # Sắp xếp mới nhất lên đầu để người dùng dễ lựa chọn
    snapshots.sort(key=lambda s: s["time"], reverse=True)
    return snapshots


def display_snapshots_table(snapshots: List[Dict]) -> None:
    """Hiển thị danh sách Snapshot dưới dạng bảng trực quan trên Terminal."""
    if not snapshots:
        print("[THÔNG BÁO] Kho lưu trữ hiện chưa có bản Snapshot nào.")
        return

    print("\n" + "=" * 92)
    print(f"{'STT':<5} | {'SHORT ID':<10} | {'THỜI GIAN TẠO':<20} | {'MÁY TRẠM':<16} | {'THƯ MỤC ĐÃ SAO LƯU'}")
    print("-" * 92)
    for idx, snap in enumerate(snapshots, start=1):
        paths_str = ", ".join(snap["paths"]) if snap["paths"] else "(Trống)"
        print(
            f"{idx:<5} | {snap['short_id']:<10} | {snap['time']:<20} | "
            f"{snap['hostname'][:16]:<16} | {paths_str}"
        )
    print("=" * 92)


def select_snapshot_interactive(snapshots: List[Dict]) -> Optional[Dict]:
    """
    Cho phép người dùng lựa chọn phiên bản Snapshot cần khôi phục theo:
    - Số thứ tự (STT) trong bảng
    - Mã Short ID / Full ID
    - Nhấn Enter hoặc nhập 'latest' để chọn phiên bản mới nhất
    """
    if not snapshots:
        return None

    display_snapshots_table(snapshots)
    while True:
        choice = input(
            "\nNhập STT hoặc Short ID muốn khôi phục (nhấn Enter để chọn bản mới nhất 'latest', 'q' để thoát): "
        ).strip()

        if choice.lower() == "q":
            return None

        if choice == "" or choice.lower() == "latest":
            selected = snapshots[0]
            print(f"[OK] Đã chọn phiên bản mới nhất: {selected['short_id']} ({selected['time']})")
            return selected

        # Kiểm tra nhập theo số thứ tự (1, 2, 3...)
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(snapshots):
                selected = snapshots[idx - 1]
                print(f"[OK] Đã chọn Snapshot #{idx}: {selected['short_id']} ({selected['time']})")
                return selected

        # Kiểm tra nhập theo Short ID hoặc Full ID
        for snap in snapshots:
            if snap["short_id"].lower() == choice.lower() or snap["id"].lower().startswith(choice.lower()):
                print(f"[OK] Đã chọn Snapshot: {snap['short_id']} ({snap['time']})")
                return snap

        print("[CẢNH BÁO] Lựa chọn không hợp lệ. Vui lòng nhập đúng STT hoặc Short ID trong bảng.")


def restore_snapshot(
    snapshot_id: str = "latest",
    target_dir: Optional[str] = None,
    include_paths: Optional[List[str]] = None,
    notify: bool = False,
) -> dict:
    """
    Khung hàm khôi phục dữ liệu từ kho lưu trữ Restic trên Amazon S3 về máy cục bộ.
    """
    env_info = load_and_verify_environment()

    destination = Path(target_dir) if target_dir else DEFAULT_RESTORE_DIR
    destination.mkdir(parents=True, exist_ok=True)

    restic_args = ["restore", snapshot_id, "--target", str(destination)]
    if include_paths:
        for item in include_paths:
            restic_args.extend(["--include", item])

    try:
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
    print("=== KIỂM TRA CHỨC NĂNG XEM & CHỌN SNAPSHOT (RESTIC SNAPSHOTS) ===")
    try:
        snaps = list_snapshots()
        chosen = select_snapshot_interactive(snaps)
        if chosen:
            print(f"\n-> Thông tin phiên bản đã chọn để khôi phục:")
            print(f"   - Full ID  : {chosen['id']}")
            print(f"   - Short ID : {chosen['short_id']}")
            print(f"   - Thời gian: {chosen['time']}")
            print(f"   - Đường dẫn: {chosen['paths']}")
        else:
            print("\n-> Không có Snapshot nào được chọn.")
    except Exception as e:
        print(f"[THÔNG BÁO / LỖI] {e}")