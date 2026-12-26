# Lesson 28: Backup and restore

## Why

Some files in this project **can't be made again**:
- `detector/data/my_labels.csv`: hours of your labelling
- `web/static/uploads/`: your photos and `history.csv`
- `detector/models/`: your trained model versions

git doesn't protect them: it has no commits yet, and `.gitignore` deliberately skips uploads, models and the password file. So until now, **one wrong click or a broken disk could lose all of it.**

## The 3-2-1 idea, in plain words

- keep **more than one** copy of important files
- on **different** devices: the laptop **and** a USB stick or cloud drive
- and make copies **regularly**, e.g. after every labelling session

A backup on the same disk protects against mistakes, but not against the disk breaking or the laptop being lost.

## The command

From the `weed-app` folder:
```
.venv\Scripts\python.exe backup.py
```
✅ You should see something like:
```
Backed up 62 files (4.6 MB) to ...\weed-app\backups\weed-app-20261222-053459.zip
Checked: every file in the zip reads back correctly.
Now copy this zip to a USB stick or cloud drive: a backup on the same disk isn't safe.
```
Then **copy that zip** off the computer.

## What's in the zip, and what's not

| In the backup | Not in it (can be rebuilt) |
|---|---|
| your labels, photos, history | `.venv`: `pip install -r requirements.txt` |
| your models and versions | the CWFID dataset (87 MB): download it again (README) |
| your password hash | caches (`__pycache__`, `.pytest_cache`) |
| all code, notebooks, lessons, tests | older backups, and `.git` |

## How it works

| Idea | In `backup.py` |
|---|---|
| **A dated name**, so a new backup never overwrites an old one | `weed-app-20261222-053459.zip` (like the photo names in lesson 23) |
| **Walk through every file** | `project.rglob("*")` |
| **Skip what can be rebuilt** | `should_skip()` checks each folder name in the path against `SKIP_FOLDERS` |
| **Paths inside the zip** match the project | `arcname=relative`, e.g. `detector/data/my_labels.csv` |
| **Compress** | `ZIP_DEFLATED` |
| **Check right away** | `testzip()` reads every file back and checks it isn't damaged |

**An untested backup is only a hope.** That's why the script checks the zip, and why I also unzipped your first backup into a scratch folder: your labels, password hash, history, model and code came back **exactly identical**.

## Restoring, safely

**Never unzip on top of your project:** that would overwrite newer work with older files. Instead:
1. Right-click the zip → **Extract All...** → choose a **new, empty** folder.
2. Look inside and find the file you need, e.g. `detector\data\my_labels.csv`.
3. Copy just that file back into the project. (Stop the server first if it's running.)

To restore the **whole** project on a new computer: extract it to a new folder, then rebuild the `.venv` (README, "Set it up again from scratch").

## Files

| File | What |
|---|---|
| `backup.py` | **new**: `make_backup()`, `should_skip()` |
| `backups/` | **new**: your backup zips (ignored by git) |
| `tests/test_backup.py` | **new**, 2 tests on a fake project: the right files are in and the skipped ones out, and the contents come back identical. 41 tests in total, all passing. |

## Your first backup is already made

`backups\weed-app-20261222-053459.zip` (62 files, 4.6 MB). **Copy it to a USB stick or cloud drive now.**
