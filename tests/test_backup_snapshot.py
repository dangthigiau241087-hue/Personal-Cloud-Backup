import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backup.backup import BackupError, backup_directory, build_repository_url, load_backup_settings
from backup.snapshot import create_snapshot, list_snapshots


class BackupSnapshotTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.log_file = Path(folder.name) / "backup_log.txt"
        patcher = patch("backup.backup.DEFAULT_LOG_FILE", self.log_file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_repository_url(self) -> None:
        self.assertEqual(
            build_repository_url("bucket-name", "us-east-1", "restic-repo"),
            "s3:s3.us-east-1.amazonaws.com/bucket-name/restic-repo",
        )
        self.assertEqual(
            build_repository_url("bucket-name", "us-east-1", "backup folder"),
            "s3:s3.us-east-1.amazonaws.com/bucket-name/backup%20folder",
        )

    def test_backup_directory(self) -> None:
        with tempfile.TemporaryDirectory() as source:
            completed = subprocess.CompletedProcess([], 0, "snapshot saved", "")
            with (
                patch("backup.backup.shutil.which", return_value="restic"),
                patch(
                    "backup.backup.load_backup_settings",
                    return_value=("bucket-name", "us-east-1", "restic-repo"),
                ),
                patch("backup.backup.subprocess.run", return_value=completed) as run,
                patch.dict("os.environ", {"RESTIC_PASSWORD": "test"}, clear=False),
            ):
                result = backup_directory(source, tags=["weekly"])

            command = run.call_args.args[0]
            self.assertIn("--tag", command)
            self.assertEqual(result.stdout, "snapshot saved")

    def test_list_snapshots_json(self) -> None:
        completed = subprocess.CompletedProcess(
            [], 0, json.dumps([{"id": "abc123", "paths": ["D:/ĐIỆN TOÁN"]}]), ""
        )
        with (
            patch("backup.snapshot.shutil.which", return_value="restic"),
            patch(
                "backup.snapshot.load_backup_settings",
                return_value=("bucket-name", "us-east-1", "restic-repo"),
            ),
            patch("backup.snapshot.subprocess.run", return_value=completed) as run,
            patch.dict("os.environ", {"RESTIC_PASSWORD": "test"}, clear=False),
        ):
            snapshots = list_snapshots(as_json=True)

        self.assertEqual(snapshots[0]["id"], "abc123")
        self.assertEqual(snapshots[0]["paths"], ["D:/ĐIỆN TOÁN"])
        self.assertEqual(run.call_args.kwargs["encoding"], "utf-8")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")

    def test_list_snapshots_rejects_invalid_json(self) -> None:
        completed = subprocess.CompletedProcess([], 0, "", "")
        with (
            patch("backup.snapshot.shutil.which", return_value="restic"),
            patch(
                "backup.snapshot.load_backup_settings",
                return_value=("bucket-name", "us-east-1", "restic-repo"),
            ),
            patch("backup.snapshot.subprocess.run", return_value=completed),
            patch.dict("os.environ", {"RESTIC_PASSWORD": "test"}, clear=False),
            self.assertRaisesRegex(RuntimeError, "JSON Snapshot"),
        ):
            list_snapshots(as_json=True)

    def test_create_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as source:
            completed = subprocess.CompletedProcess([], 0, "snapshot saved", "")
            with (
                patch("backup.backup.shutil.which", return_value="restic"),
                patch(
                    "backup.backup.load_backup_settings",
                    return_value=("bucket-name", "us-east-1", "restic-repo"),
                ),
                patch("backup.backup.subprocess.run", return_value=completed) as run,
                patch.dict("os.environ", {"RESTIC_PASSWORD": "test"}, clear=False),
            ):
                create_snapshot(source, tags=["test"])

            command = run.call_args.args[0]
            self.assertIn("backup", command)
            self.assertIn("test", command)

    def test_missing_source(self) -> None:
        missing = Path(tempfile.gettempdir()) / "missing-backup-source"
        with self.assertRaises(BackupError) as raised:
            backup_directory(missing)
        self.assertEqual(raised.exception.code, "INVALID_SOURCE")
        self.assertIn("THẤT BẠI [INVALID_SOURCE]", self.log_file.read_text(encoding="utf-8"))

    def test_settings_load_from_config_and_verify_credentials(self) -> None:
        with (
            patch(
                "security.credentials.load_project_config",
                return_value={
                    "s3_bucket": "configured-bucket",
                    "aws_region": "ap-southeast-1",
                    "s3_prefix": "configured-prefix",
                    "restic_password": "test-password",
                },
            ),
            patch("security.credentials.load_and_verify_environment") as verify,
        ):
            settings = load_backup_settings()

        self.assertEqual(
            settings,
            ("configured-bucket", "ap-southeast-1", "configured-prefix"),
        )
        verify.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
