import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from security.credentials import load_and_verify_environment

SENSITIVE_ENV_KEYS = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "RESTIC_PASSWORD",
)

RESTIC_CHECK_EXIT_CODES = {
    0: "Thành công — repository toàn vẹn về cấu trúc, không phát hiện lỗi.",
    1: "Lỗi kiểm tra — phát hiện vấn đề trong repository hoặc lỗi khi chạy restic check.",
    2: "Lỗi Go runtime trong tiến trình Restic.",
    10: "Repository không tồn tại hoặc chưa được khởi tạo (chưa chạy 'restic init').",
    11: "Repository đang bị khóa (locked) bởi một tiến trình Restic khác.",
    12: "Mật khẩu repository (RESTIC_PASSWORD) không chính xác.",
    130: "Lệnh restic check đã bị hủy giữa chừng (SIGINT/SIGTERM).",
}


def _redact_secrets(text: str) -> str:
    """Ẩn các giá trị bí mật nếu vô tình xuất hiện trong stdout, stderr hoặc thông báo lỗi."""
    sanitized = text
    for key in SENSITIVE_ENV_KEYS:
        secret = os.environ.get(key)
        if secret:
            sanitized = sanitized.replace(secret, "***REDACTED***")
    return sanitized


def check_restic_installed() -> str:
    """Kiểm tra công cụ Restic CLI đã được cài đặt và cấu hình PATH chưa."""
    restic_path = shutil.which("restic")
    if not restic_path:
        raise FileNotFoundError(
            "Không tìm thấy lệnh 'restic' trong hệ thống. "
            "Vui lòng kiểm tra cài đặt Restic và biến môi trường PATH."
        )
    return restic_path


def interpret_exit_code(exit_code: int) -> str:
    """Diễn giải mã thoát (exit code) của lệnh restic check sang tiếng Việt."""
    return RESTIC_CHECK_EXIT_CODES.get(
        exit_code,
        f"Mã thoát không xác định ({exit_code}).",
    )


def _notify_verify_failure(result: Dict[str, Any]) -> None:
    """Gửi cảnh báo qua Amazon SNS khi kiểm tra thất bại (không che lỗi gốc)."""
    subject = f"[Cloud Backup] ALERT: Verify FAILED ({result['mode']}, code {result['exit_code']})"
    detail = _redact_secrets(result["error_message"] or result["summary"])[:1500]
    message = (
        "CANH BAO: KIEM TRA TOAN VEN REPOSITORY THAT BAI\n"
        f"Chế độ kiểm tra : {result['mode']}\n"
        f"Câu lệnh        : {result['command'] or '(Chưa chạy)'}\n"
        f"Mã thoát        : {result['exit_code']}\n"
        f"Thời gian chạy  : {result['duration_seconds']} giây\n"
        f"Đánh giá        : {result['summary']}\n\n"
        f"Chi tiết lỗi:\n{detail}"
    )

    try:
        from notification.notification import send_sns_notification

        result["sns_message_id"] = send_sns_notification(subject, message)
        result["alert_sent"] = True
    except Exception as exc:
        result["alert_sent"] = False
        result["alert_error"] = _redact_secrets(f"{type(exc).__name__}: {exc}")


def verify_repository(
    retry_lock: str = "2m",
    with_cache: bool = False,
    read_data: bool = False,
    read_data_subset: Optional[str] = None,
    notify_on_failure: bool = True,
) -> Dict[str, Any]:
    """
    Chạy lệnh 'restic check' để kiểm tra tính toàn vẹn repository trên S3.
    - Mặc định (read_data=False): chỉ kiểm tra cấu trúc (dùng sau mỗi lần backup).
    - read_data=True: tải và kiểm tra toàn bộ dữ liệu gốc (chạy định kỳ).
    - read_data_subset: chỉ kiểm tra một phần dữ liệu (vd: '1/7' hoặc '10%').
    - notify_on_failure=True: tự động gửi cảnh báo Amazon SNS khi thất bại.
    """
    started_at = datetime.now().astimezone()
    start_perf = time.perf_counter()
    subset = read_data_subset.strip() if read_data_subset else ""

    if read_data:
        mode = "full_data_check"
    elif subset:
        mode = f"subset_data_check ({subset})"
    else:
        mode = "structure_check"

    result: Dict[str, Any] = {
        "ok": False,
        "status": "FAILED",
        "mode": mode,
        "timestamp": started_at.isoformat(timespec="seconds"),
        "duration_seconds": 0.0,
        "repository": "",
        "command": "",
        "exit_code": -1,
        "summary": "",
        "stdout": "",
        "stderr": "",
        "error_message": "",
        "alert_sent": False,
        "sns_message_id": "",
        "alert_error": "",
    }

    try:
        if read_data and subset:
            raise ValueError(
                "Không thể dùng đồng thời --read-data và --read-data-subset."
            )

        env_info = load_and_verify_environment()
        result["repository"] = env_info["restic_repository"]

        check_restic_installed()

        cmd = ["restic", "check"]
        if retry_lock:
            cmd.extend(["--retry-lock", retry_lock])
        if with_cache:
            cmd.append("--with-cache")
        if read_data:
            cmd.append("--read-data")
        elif subset:
            cmd.extend(["--read-data-subset", subset])

        result["command"] = " ".join(cmd)

        proc = subprocess.run(
            cmd,
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        stdout_text = _redact_secrets((proc.stdout or "").strip())
        stderr_text = _redact_secrets((proc.stderr or "").strip())

        result["exit_code"] = proc.returncode
        result["stdout"] = stdout_text
        result["stderr"] = stderr_text

        if proc.returncode == 0:
            result["ok"] = True
            result["status"] = "SUCCESS"
            if read_data:
                result["summary"] = (
                    "Thành công — repository toàn vẹn về cấu trúc và toàn bộ "
                    "dữ liệu gốc, không phát hiện lỗi."
                )
            elif subset:
                result["summary"] = (
                    "Thành công — repository toàn vẹn về cấu trúc và phần "
                    f"dữ liệu kiểm tra ({subset}), không phát hiện lỗi."
                )
            else:
                result["summary"] = interpret_exit_code(proc.returncode)
        else:
            result["summary"] = interpret_exit_code(proc.returncode)
            result["error_message"] = stderr_text or stdout_text or result["summary"]

    except Exception as exc:
        result["ok"] = False
        result["status"] = "FAILED"
        result["summary"] = f"Không thể thực thi kiểm tra repository ({type(exc).__name__})."
        result["error_message"] = _redact_secrets(str(exc))

    result["duration_seconds"] = round(time.perf_counter() - start_perf, 2)

    if not result["ok"] and notify_on_failure:
        _notify_verify_failure(result)

    return result


def print_verify_report(result: Dict[str, Any]) -> None:
    """Hiển thị báo cáo kiểm tra repository trên Terminal."""
    print("\n=== KẾT QUẢ KIỂM TRA REPOSITORY (RESTIC CHECK) ===")
    print(f"Thời gian bắt đầu : {result['timestamp']}")
    print(f"Chế độ kiểm tra   : {result['mode']}")
    print(f"Repository        : {result['repository'] or '(Chưa nạp được)'}")
    print(f"Câu lệnh          : {result['command'] or '(Chưa chạy)'}")
    print(f"Trạng thái        : {result['status']} (exit code: {result['exit_code']})")
    print(f"Thời gian chạy    : {result['duration_seconds']} giây")
    print(f"Đánh giá          : {result['summary']}")

    if not result["ok"]:
        if result.get("alert_sent"):
            print(f"Cảnh báo SNS      : ĐÃ GỬI (Message ID: {result['sns_message_id']})")
        elif result.get("alert_error"):
            print(f"Cảnh báo SNS      : THẤT BẠI ({result['alert_error']})")
        else:
            print("Cảnh báo SNS      : BỎ QUA")

    if result["stdout"]:
        print("\n--- STDOUT ---")
        print(result["stdout"])

    if result["stderr"]:
        print("\n--- STDERR ---")
        print(result["stderr"])

    if not result["ok"] and result["error_message"] and not result["stderr"]:
        print(f"\n--- CHI TIẾT LỖI ---\n{result['error_message']}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Kiểm tra tính toàn vẹn repository Restic trên Amazon S3"
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--read-data",
        action="store_true",
        help="Tải và kiểm tra toàn bộ dữ liệu gốc trong repository (định kỳ).",
    )
    mode_group.add_argument(
        "--read-data-subset",
        metavar="SUBSET",
        help="Chỉ đọc một phần dữ liệu (vd: 1/7 hoặc 10%%).",
    )
    parser.add_argument(
        "--retry-lock",
        default="2m",
        help="Thời gian chờ nếu repository đang bị khóa (mặc định: 2m).",
    )
    parser.add_argument(
        "--with-cache",
        action="store_true",
        help="Dùng lại thư mục cache sẵn có.",
    )
    parser.add_argument(
        "--no-notify",
        action="store_true",
        help="Không gửi cảnh báo Amazon SNS khi kiểm tra thất bại.",
    )
    args = parser.parse_args()

    verify_result = verify_repository(
        retry_lock=args.retry_lock,
        with_cache=args.with_cache,
        read_data=args.read_data,
        read_data_subset=args.read_data_subset,
        notify_on_failure=not args.no_notify,
    )
    print_verify_report(verify_result)

    exit_code = 0 if verify_result["ok"] else (
        verify_result["exit_code"] if verify_result["exit_code"] > 0 else 1
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()