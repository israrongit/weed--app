"""Tests for backup.py (lesson 28), on a small fake project in a temporary folder."""

import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))     # backup.py is in the weed-app folder
import backup  # noqa: E402


def make_fake_project(root):
    """A few files where the real ones would be, plus folders that must be skipped."""
    files = ["detector/data/my_labels.csv", "web/static/uploads/history.csv",
             "web/password_hash.txt", "detector/models/my_forest.joblib", "web/app.py",
             ".venv/Lib/huge.dll", "detector/data/cwfid/images/001_image.png",
             "web/__pycache__/app.pyc", "backups/old-backup.zip"]
    for name in files:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(f"contents of {name}")


def test_backup_keeps_my_work_and_skips_what_can_be_rebuilt(tmp_path):
    make_fake_project(tmp_path)

    zip_path, count = backup.make_backup(project=tmp_path, backup_dir=tmp_path / "backups")

    with zipfile.ZipFile(zip_path) as archive:
        names = set(archive.namelist())
    assert names == {"detector/data/my_labels.csv", "web/static/uploads/history.csv",
                     "web/password_hash.txt", "detector/models/my_forest.joblib", "web/app.py"}
    assert count == 5


def test_backup_contents_are_identical(tmp_path):
    make_fake_project(tmp_path)

    zip_path, _ = backup.make_backup(project=tmp_path, backup_dir=tmp_path / "backups")

    with zipfile.ZipFile(zip_path) as archive:
        restored = archive.read("detector/data/my_labels.csv").decode()
    assert restored == "contents of detector/data/my_labels.csv"
