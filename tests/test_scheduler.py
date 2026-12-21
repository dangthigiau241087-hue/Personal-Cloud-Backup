import subprocess
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from backup.scheduler import run_scheduled_backup


class SchedulerTests(unittest.TestCase):
    def setUp(self) -> None:
        stack = ExitStack()
        self.addCleanup(stack.close)
        folder = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.source = folder / "source"
        self.source.mkdir()
        self.log_file = folder / "backup_log.txt"
        stack.enter_context(patch("backup.backup.shutil.which", return_value="restic"))
        stack.enter_context(patch(
            "backup.backup.load_backup_settings",
            return_value=("test-bucket", "us-east-1", "repo"),
        ))
        stack.enter_context(patch.dict("os.environ", {"RESTIC_PASSWORD": "test-password"}))
        self.run = stack.enter_context(patch("backup.backup.subprocess.run"))

    def test_success_is_logged(self) -> None:
        self.run.return_value = subprocess.CompletedProcess([], 0, "snapshot abc123 saved\n", "")
        status = run_scheduled_backup(self.source, self.log_file)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertEqual(status, 0)
        self.assertIn("THÀNH CÔNG [OK]", log)
        self.assertIn("snapshot abc123 saved", log)
        self.assertEqual(len(log.splitlines()), 1)

    def test_failure_is_logged_and_returns_nonzero(self) -> None:
        self.run.side_effect = subprocess.CalledProcessError(
            1, ["restic"], stderr="repository unavailable",
        )
        status = run_scheduled_backup(self.source, self.log_file)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertEqual(status, 1)
        self.assertIn("THẤT BẠI [RESTIC_FAILED]", log)
        self.assertIn("repository unavailable", log)
        self.assertEqual(len(log.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
