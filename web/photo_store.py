"""Stored photos: get an upload ready, and keep the history list (lessons 23, 27, 30).

Moved out of app.py in lesson 33. The rule: every function gets the files it works on as
ARGUMENTS (e.g. history_file). This module never decides WHERE files are; app.py does.
That keeps it easy to test, and the tests' temporary folders keep working.
"""

import csv
import logging
import time

from PIL import Image, ImageOps

log = logging.getLogger("weedapp")      # the same diary as app.py (lesson 29): same name = same logger

HISTORY_HEADER = ["photo_name", "original_name", "uploaded_at", "weeds", "crops", "unsure"]
ORIENTATION = 0x0112                    # the EXIF tag number for "how to turn me"


def prepare_photo(photo_path, max_side, small_side):
    """Lesson 30: get an uploaded photo ready, BEFORE anything is measured. Returns a note or None.

    1. Upright: phones often store a photo sideways, plus a small tag (EXIF) saying "turn me
       90°". Viewers obey the tag; our code reads raw pixels. exif_transpose turns the pixels
       for real, so the boxes match what you see.
    2. Not too big: shrink so the longest side is at most max_side. thumbnail() keeps the shape
       (it never stretches) and only ever makes pictures smaller.
    The file is only written again if something changed, so normal photos stay untouched.
    """
    picture = Image.open(photo_path)
    original_size = picture.size
    needs_turning = picture.getexif().get(ORIENTATION, 1) != 1     # 1 = "already upright"
    upright = ImageOps.exif_transpose(picture)        # always a copy (turned if needed)
    changed = needs_turning
    if max(upright.size) > max_side:
        upright.thumbnail((max_side, max_side))       # shrinks the copy in place
        changed = True
    if changed:
        upright.save(photo_path)
        log.info("Prepared %s: %dx%d -> %dx%d", photo_path.name, *original_size, *upright.size)

    if max(upright.size) < small_side:
        return (f"Small photo ({upright.size[0]}×{upright.size[1]} pixels): many plants are too few "
                f"pixels to be found, and their measurements are less reliable. For labelling, "
                f"use the full-size photo (at least {small_side} pixels on the longest side).")
    return None


def add_to_history(history_file, photo_name, original_name, counts):
    """Append one row to history_file (and write the header first if the file is new)."""
    is_new = not history_file.exists()
    with open(history_file, "a", newline="", encoding="utf-8") as f:     # "a" = add at the end
        writer = csv.writer(f)
        if is_new:
            writer.writerow(HISTORY_HEADER)
        writer.writerow([photo_name, original_name, time.strftime("%Y-%m-%d %H:%M"),
                         counts["weeds"], counts["crops"], counts["unsure"]])


def read_history(history_file):
    """All history rows as dictionaries, oldest first ([] if there's no history yet)."""
    if not history_file.exists():
        return []
    with open(history_file, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def find_in_history(history_file, photo_name):
    """The history row of this photo, or None. Only photos in the history may be opened, saved
    or deleted: an "allow-list", so a made-up name from the browser can never reach other files."""
    for row in read_history(history_file):
        if row["photo_name"] == photo_name:
            return row
    return None


def remove_from_history(history_file, photo_name):
    """Write history_file again without this photo's row ("w", like my_labels.csv)."""
    keep = [row for row in read_history(history_file) if row["photo_name"] != photo_name]
    with open(history_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HISTORY_HEADER)
        writer.writeheader()
        writer.writerows(keep)
