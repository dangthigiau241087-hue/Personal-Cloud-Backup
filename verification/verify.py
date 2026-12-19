import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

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


def verify_repository(
    retry_lock: str = "2m",
    with_cache: bool = False,
) -> Dict[str, Any]:
    """
    Chạy lệnh 'restic check' để kiểm tra tính toàn vẹn cấu trúc repository trên S3.
    Trả về dictionary chuẩn để tái sử dụng cho Backup, SNS và Logging ở các nhiệm vụ sau.
    """
    started_at = datetime.now().astimezone()
    start_perf = time.perf_counter()

    result: Dict[str, Any] = {
        "ok": False,
        "status": "FAILED",
        "mode": "structure_check",
        "timestamp": started_at.isoformat(timespec="seconds"),
        "duration_seconds": 0.0,
        "repository": "",
        "command": "",
        "exit_code": -1,
        "summary": "",
        "stdout": "",
        "stderr": "",
        "error_message": "",
    }

    try:
        # 1. Nạp cấu hình từ config.json và xác thực AWS STS
        env_info = load_and_verify_environment()
        result["repository"] = env_info["restic_repository"]

        # 2. Kiểm tra Restic CLI sẵn sàng
        check_restic_installed()

        # 3. Xây dựng câu lệnh restic check
        cmd = ["restic", "check"]
        if retry_lock:
            cmd.extend(["--retry-lock", retry_lock])
        if with_cache:
            cmd.append("--with-cache")

        result["command"] = " ".join(cmd)

        # 4. Thực thi qua subprocess với biến môi trường đã nạp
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
        result["summary"] = interpret_exit_code(proc.returncode)

        if proc.returncode == 0:
            result["ok"] = True
            result["status"] = "SUCCESS"
        else:
            result["error_message"] = stderr_text or stdout_text or result["summary"]

    except Exception as exc:
        result["ok"] = False
        result["status"] = "FAILED"
        result["summary"] = f"Không thể thực thi kiểm tra repository ({type(exc).__name__})."
        result["error_message"] = _redact_secrets(str(exc))

    finally:
        result["duration_seconds"] = round(time.perf_counter() - start_perf, 2)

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

    if result["stdout"]:
        print("\n--- STDOUT ---")
        print(result["stdout"])

    if result["stderr"]:
        print("\n--- STDERR ---")
        print(result["stderr"])

    if not result["ok"] and result["error_message"] and not result["stderr"]:
        print(f"\n--- CHI TIẾT LỖI ---\n{result['error_message']}")


if __name__ == "__main__":
    verify_result = verify_repository()
    print_verify_report(verify_result)

    exit_code = 0 if verify_result["ok"] else (
        verify_result["exit_code"] if verify_result["exit_code"] > 0 else 1
    )
    sys.exit(exit_code)