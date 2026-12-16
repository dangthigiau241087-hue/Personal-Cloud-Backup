import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backup.scheduler import run_scheduled_backup


class SchedulerTests(unittest.TestCase):
    def test_success_is_logged(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "reports" / "backup_log.txt"
            result = subprocess.CompletedProcess(
                [], 0, "snapshot abc123 saved\n", ""
            )
            with patch("backup.scheduler.backup_directory", return_value=result) as backup:
                status = run_scheduled_backup("data/sample_data", log_file)

            backup.assert_called_once_with(
                Path("data/sample_data"), tags=["scheduled"]
            )
            self.assertEqual(status, 0)
            self.assertIn("THÀNH CÔNG", log_file.read_text(encoding="utf-8"))
            self.assertIn("snapshot abc123 saved", log_file.read_text(encoding="utf-8"))

    def test_failure_is_logged_and_returns_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "backup_log.txt"
            failure = subprocess.CalledProcessError(
                1, ["restic"], stderr="repository unavailable"
            )
            with patch("backup.scheduler.backup_directory", side_effect=failure):
                status = run_scheduled_backup("data/sample_data", log_file)

            log = log_file.read_text(encoding="utf-8")
            self.assertEqual(status, 1)
            self.assertIn("THẤT BẠI", log)
            self.assertIn("repository unavailable", log)


if __name__ == "__main__":
    unittest.main()
