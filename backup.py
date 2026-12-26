r"""Back up the whole project into one dated zip file (lesson 28).

From the weed-app folder:
    .venv\Scripts\python.exe backup.py

Makes e.g. backups\weed-app-20261222-101500.zip with everything EXCEPT what can be
downloaded or rebuilt again: the .venv, the CWFID dataset, caches, and older backups.
Then copy that zip somewhere ELSE (USB stick, cloud drive): a backup on the same disk
doesn't survive the disk breaking.
"""

import time
import zipfile
from pathlib import Path

PROJECT = Path(__file__).parent
BACKUP_DIR = PROJECT / "backups"

# Folders that are never backed up (matched by name, anywhere in the project)
SKIP_FOLDERS = {
    ".venv",              # rebuild: pip install -r requirements.txt (lesson 20)
    "cwfid",              # 87 MB, download again (README)
    "backups",            # don't put old backups inside new ones
    ".git",               # git keeps its own history
    "__pycache__", ".pytest_cache", ".ipynb_checkpoints",   # made automatically
}


def should_skip(relative_path):
    """True if a file lies inside one of the SKIP_FOLDERS."""
    return any(part in SKIP_FOLDERS for part in relative_path.parts)


def make_backup(project=PROJECT, backup_dir=BACKUP_DIR):
    """Zip every project file that isn't skipped. Returns (zip path, number of files)."""
    backup_dir.mkdir(exist_ok=True)
    zip_path = backup_dir / f"weed-app-{time.strftime('%Y%m%d-%H%M%S')}.zip"

    count = 0
    # ZIP_DEFLATED = compress (smaller file). "w" = make a new zip.
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(project.rglob("*")):           # rglob("*") = every file in every folder
            relative = path.relative_to(project)           # e.g. detector/data/my_labels.csv
            if path.is_file() and not should_skip(relative):
                archive.write(path, arcname=relative)      # store it under its path INSIDE the project
                count += 1

    # Check the backup right away: read every file back and compare its checksum.
    # testzip() returns None if all is fine, or the name of the first broken file.
    with zipfile.ZipFile(zip_path) as archive:
        broken = archive.testzip()
    if broken is not None:
        raise RuntimeError(f"The backup is broken at {broken}. Try again.")

    return zip_path, count


if __name__ == "__main__":
    zip_path, count = make_backup()
    size_mb = zip_path.stat().st_size / 1024 / 1024
    print(f"Backed up {count} files ({size_mb:.1f} MB) to {zip_path}")
    print("Checked: every file in the zip reads back correctly.")
    print("Now copy this zip to a USB stick or cloud drive: a backup on the same disk isn't safe.")
