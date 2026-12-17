import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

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
    """Hàm lõi gọi tiến trình Restic CLI qua subprocess với biến môi trường đã nạp."""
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


def calculate_sha256(file_path: Path) -> str:
    """Tính mã băm SHA-256 của một tệp tin để kiểm tra tính toàn vẹn dữ liệu."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def verify_restored_integrity(original_path: Path, restored_path: Path) -> Dict:
    """Đối chiếu tính toàn vẹn (mã băm SHA-256) giữa dữ liệu gốc và dữ liệu đã khôi phục."""
    if not original_path.exists():
        return {
            "verified": False,
            "reason": f"Không tìm thấy đường dẫn gốc '{original_path}' để đối chiếu.",
            "checked_files": [],
        }

    checked_files: List[Dict] = []
    all_matched = True

    if original_path.is_file():
        orig_hash = calculate_sha256(original_path)
        rest_hash = calculate_sha256(restored_path)
        matched = orig_hash == rest_hash
        all_matched = matched
        checked_files.append(
            {
                "file": original_path.name,
                "original_sha256": orig_hash,
                "restored_sha256": rest_hash,
                "matched": matched,
            }
        )
    else:
        orig_files = sorted([p for p in original_path.rglob("*") if p.is_file()])
        for orig_file in orig_files:
            rel_path = orig_file.relative_to(original_path)
            rest_file = restored_path / rel_path
            if not rest_file.exists():
                all_matched = False
                checked_files.append(
                    {
                        "file": str(rel_path),
                        "original_sha256": calculate_sha256(orig_file),
                        "restored_sha256": "MISSING",
                        "matched": False,
                    }
                )
                continue

            orig_hash = calculate_sha256(orig_file)
            rest_hash = calculate_sha256(rest_file)
            matched = orig_hash == rest_hash
            if not matched:
                all_matched = False
            checked_files.append(
                {
                    "file": str(rel_path),
                    "original_sha256": orig_hash,
                    "restored_sha256": rest_hash,
                    "matched": matched,
                }
            )

    return {
        "verified": all_matched and len(checked_files) > 0,
        "total_checked": len(checked_files),
        "checked_files": checked_files,
    }


def list_snapshots() -> List[Dict]:
    """Truy vấn danh sách toàn bộ Snapshot hiện có trên kho lưu trữ S3."""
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
    """Cho phép người dùng lựa chọn phiên bản Snapshot cần khôi phục."""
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

        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(snapshots):
                selected = snapshots[idx - 1]
                print(f"[OK] Đã chọn Snapshot #{idx}: {selected['short_id']} ({selected['time']})")
                return selected

        for snap in snapshots:
            if snap["short_id"].lower() == choice.lower() or snap["id"].lower().startswith(choice.lower()):
                print(f"[OK] Đã chọn Snapshot: {snap['short_id']} ({snap['time']})")
                return snap

        print("[CẢNH BÁO] Lựa chọn không hợp lệ. Vui lòng nhập đúng STT hoặc Short ID trong bảng.")


def list_files_in_snapshot(snapshot_id: str = "latest") -> List[Dict]:
    """Liệt kê các tập tin có bên trong một Snapshot bằng lệnh 'restic ls --json'."""
    load_and_verify_environment()
    proc = run_restic_command(["ls", snapshot_id, "--json"])

    files: List[Dict] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        node = json.loads(line)
        if node.get("struct_type") == "node" and node.get("type") == "file":
            files.append(
                {
                    "name": node.get("name", ""),
                    "path": node.get("path", ""),
                    "size": node.get("size", 0),
                }
            )
    return files


def list_directories_in_snapshot(snapshot_id: str = "latest") -> List[Dict]:
    """Liệt kê các thư mục có bên trong một Snapshot bằng lệnh 'restic ls --json'."""
    load_and_verify_environment()
    proc = run_restic_command(["ls", snapshot_id, "--json"])

    directories: List[Dict] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        node = json.loads(line)
        if node.get("struct_type") == "node" and node.get("type") == "dir":
            directories.append(
                {
                    "name": node.get("name", ""),
                    "path": node.get("path", ""),
                }
            )
    return directories


def _normalize_restic_include_pattern(target_path: str) -> str:
    """Chuẩn hóa đường dẫn tập tin/thư mục đầu vào thành mẫu --include hợp lệ cho Restic."""
    cleaned = target_path.strip().strip('"').strip("'")
    if not cleaned:
        raise ValueError("Đường dẫn hoặc tên đối tượng cần khôi phục không được để trống.")

    if "/" not in cleaned and "\\" not in cleaned:
        return f"**/{cleaned}"

    posix_path = cleaned.replace("\\", "/")
    if len(posix_path) >= 2 and posix_path[1] == ":":
        drive = posix_path[0]
        rest = posix_path[2:].lstrip("/")
        return f"/{drive}/{rest}"

    if not posix_path.startswith("/"):
        posix_path = "/" + posix_path
    return posix_path


def restore_snapshot(
    snapshot_id: str = "latest",
    target_dir: Optional[str] = None,
    include_paths: Optional[List[str]] = None,
    notify: bool = False,
) -> dict:
    """Khung hàm khôi phục dữ liệu từ kho lưu trữ Restic trên Amazon S3 về máy cục bộ."""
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
            filter_info = ", ".join(include_paths) if include_paths else "Toan bo Snapshot"
            msg_id = send_sns_notification(
                subject=f"[Cloud Backup] Khoi phuc du lieu thanh cong ({snapshot_id})",
                message=(
                    f"Trạng thái        : THÀNH CÔNG\n"
                    f"Snapshot ID       : {snapshot_id}\n"
                    f"Đối tượng lọc     : {filter_info}\n"
                    f"Thư mục đích      : {summary['target_dir']}\n"
                    f"Chi tiết Restic   :\n{summary['output'] or 'Hoàn tất giải nén dữ liệu từ S3.'}"
                ),
            )
            summary["sns_message_id"] = msg_id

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


def restore_single_file(
    file_path_or_name: str,
    snapshot_id: str = "latest",
    target_dir: Optional[str] = None,
    notify: bool = False,
) -> dict:
    """Khôi phục một tập tin cụ thể từ Snapshot trên S3 về thư mục đích trên máy cục bộ."""
    include_pattern = _normalize_restic_include_pattern(file_path_or_name)
    expected_filename = Path(file_path_or_name.replace("\\", "/")).name

    dest = Path(target_dir) if target_dir else (DEFAULT_RESTORE_DIR / "single_file")
    result = restore_snapshot(
        snapshot_id=snapshot_id,
        target_dir=str(dest),
        include_paths=[include_pattern],
        notify=notify,
    )

    exact_candidate = None
    if "*" not in include_pattern:
        parts = [part for part in include_pattern.replace("\\", "/").split("/") if part]
        if parts:
            candidate = dest.joinpath(*parts)
            if candidate.exists() and candidate.is_file():
                exact_candidate = candidate

    if exact_candidate is not None:
        restored_file_path = exact_candidate
    else:
        matched_files = [
            p for p in dest.rglob("*") if p.is_file() and p.name.lower() == expected_filename.lower()
        ]
        if not matched_files:
            raise FileNotFoundError(
                f"Không tìm thấy tập tin '{file_path_or_name}' trong Snapshot '{snapshot_id}'."
            )
        restored_file_path = max(matched_files, key=lambda p: len(p.parts))

    result["restored_file"] = str(restored_file_path.resolve())
    result["file_size_bytes"] = restored_file_path.stat().st_size
    result["include_pattern"] = include_pattern
    return result


def restore_directory(
    dir_path_or_name: str,
    snapshot_id: str = "latest",
    target_dir: Optional[str] = None,
    notify: bool = False,
) -> dict:
    """Khôi phục toàn bộ một thư mục cụ thể từ Snapshot trên S3 về thư mục đích trên máy cục bộ."""
    cleaned = dir_path_or_name.strip().strip('"').strip("'")
    if not cleaned:
        raise ValueError("Tên hoặc đường dẫn thư mục cần khôi phục không được để trống.")

    expected_dirname = Path(cleaned.replace("\\", "/")).name

    include_pattern = _normalize_restic_include_pattern(cleaned)
    snapshot_dirs = list_directories_in_snapshot(snapshot_id)
    for d in snapshot_dirs:
        if d["name"].lower() == expected_dirname.lower() or d["path"].lower() == include_pattern.lower():
            include_pattern = d["path"]
            break

    dest = Path(target_dir) if target_dir else (DEFAULT_RESTORE_DIR / "directory")
    result = restore_snapshot(
        snapshot_id=snapshot_id,
        target_dir=str(dest),
        include_paths=[include_pattern],
        notify=notify,
    )

    exact_candidate = None
    if "*" not in include_pattern:
        parts = [part for part in include_pattern.replace("\\", "/").split("/") if part]
        if parts:
            candidate = dest.joinpath(*parts)
            if candidate.exists() and candidate.is_dir():
                exact_candidate = candidate

    if exact_candidate is not None:
        restored_dir_path = exact_candidate
    else:
        matched_dirs = [
            p for p in dest.rglob("*") if p.is_dir() and p.name.lower() == expected_dirname.lower()
        ]
        if not matched_dirs:
            raise FileNotFoundError(
                f"Không tìm thấy thư mục '{dir_path_or_name}' trong Snapshot '{snapshot_id}'."
            )
        restored_dir_path = max(matched_dirs, key=lambda p: len(p.parts))

    restored_files = [f for f in restored_dir_path.rglob("*") if f.is_file()]
    total_size = sum(f.stat().st_size for f in restored_files)

    result["restored_directory"] = str(restored_dir_path.resolve())
    result["include_pattern"] = include_pattern
    result["restored_files_count"] = len(restored_files)
    result["restored_files"] = [str(f.relative_to(restored_dir_path)) for f in restored_files]
    result["total_size_bytes"] = total_size
    return result


if __name__ == "__main__":
    print("=== KIỂM THỬ TỔNG HỢP KHÔI PHỤC DỮ LIỆU, ĐỐI CHIẾU SHA-256 & CẢNH BÁO SNS ===")
    try:
        snaps = list_snapshots()
        chosen = select_snapshot_interactive(snaps)
        if not chosen:
            print("Đã hủy thao tác.")
            sys.exit(0)

        snap_id = chosen["short_id"]
        print("\nChọn chế độ khôi phục:")
        print("  1. Khôi phục một tập tin cụ thể")
        print("  2. Khôi phục một thư mục cụ thể (Mặc định)")
        mode = input("Nhập lựa chọn (1 hoặc 2, nhấn Enter chọn 2): ").strip()

        send_alert_input = input("Gửi email thông báo qua Amazon SNS sau khi khôi phục? (y/n, mặc định y): ").strip().lower()
        enable_notify = send_alert_input != "n"

        if mode == "1":
            files_in_snap = list_files_in_snapshot(snap_id)
            print(f"\nDanh sách tập tin hiện có trong Snapshot {snap_id}:")
            for f in files_in_snap:
                print(f"  - {f['path']} ({f['size']} bytes)")

            target_file = input("\nNhập tên hoặc đường dẫn tập tin muốn khôi phục: ").strip()
            if not target_file and files_in_snap:
                target_file = files_in_snap[0]["name"]

            res = restore_single_file(file_path_or_name=target_file, snapshot_id=snap_id, notify=enable_notify)
            restored_p = Path(res["restored_file"])
            local_orig = BASE_DIR / "data" / "sample_data" / restored_p.name
            if not local_orig.exists():
                local_orig = BASE_DIR / "sample_data" / restored_p.name

            print("\n[OK] Khôi phục tập tin cụ thể thành công!")
            print(f"     - Snapshot ID     : {res['snapshot_id']}")
            print(f"     - Tệp đã khôi phục: {res['restored_file']} ({res['file_size_bytes']} bytes)")
            if "sns_message_id" in res:
                print(f"     - SNS Message ID  : {res['sns_message_id']}")

            if local_orig.exists():
                integrity = verify_restored_integrity(local_orig, restored_p)
                status_text = "KHỚP 100% (TOÀN VẸN)" if integrity["verified"] else "SAI LỆCH"
                print(f"     - Kiểm tra SHA-256: {status_text}")
                for item in integrity["checked_files"]:
                    print(f"       * {item['file']}: {item['restored_sha256']}")
        else:
            dirs_in_snap = list_directories_in_snapshot(snap_id)
            print(f"\nDanh sách thư mục hiện có trong Snapshot {snap_id}:")
            for d in dirs_in_snap:
                print(f"  - {d['path']}")

            target_folder = input("\nNhập tên hoặc đường dẫn thư mục muốn khôi phục (mặc định 'sample_data'): ").strip()
            if not target_folder:
                target_folder = "sample_data"

            res = restore_directory(dir_path_or_name=target_folder, snapshot_id=snap_id, notify=enable_notify)
            restored_d = Path(res["restored_directory"])
            local_orig_dir = BASE_DIR / "data" / restored_d.name
            if not local_orig_dir.exists():
                local_orig_dir = BASE_DIR / restored_d.name

            print("\n[OK] Khôi phục thư mục thành công!")
            print(f"     - Snapshot ID        : {res['snapshot_id']}")
            print(f"     - Thư mục đã tải về  : {res['restored_directory']}")
            print(f"     - Số lượng tập tin   : {res['restored_files_count']} tệp ({res['restored_files']})")
            print(f"     - Tổng dung lượng    : {res['total_size_bytes']} bytes")
            if "sns_message_id" in res:
                print(f"     - SNS Message ID     : {res['sns_message_id']}")

            if local_orig_dir.exists():
                integrity = verify_restored_integrity(local_orig_dir, restored_d)
                status_text = "KHỚP 100% (TOÀN VẸN)" if integrity["verified"] else "SAI LỆCH"
                print(f"     - Kiểm tra SHA-256   : {status_text}")
                for item in integrity["checked_files"]:
                    print(f"       * {item['file']}: {item['restored_sha256']}")
    except Exception as e:
        print(f"\n[LỖI KIỂM THỬ] {e}")