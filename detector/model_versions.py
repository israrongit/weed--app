"""Model versions (lesson 14): keep every retrained model, its scores, and which one is in use.

Everything lives in one folder, e.g. detector/models/versions/:
    v1.joblib, v2.joblib, ...   one saved model per retrain
    versions.csv                one line per version: when, how many labels, honest scores
    active.txt                  the number of the version the app is using
"""

import csv
import time

import joblib

COLUMNS = ["version", "trained_at", "plants", "photos", "crops", "weeds",
           "weeds_caught", "crops_ok", "accuracy", "baseline_accuracy"]


def list_versions(folder):
    """All saved versions, oldest first, as a list of dictionaries (empty list if there are none)."""
    log = folder / "versions.csv"
    if not log.exists():
        return []
    with open(log, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_version(folder, model, report):
    """Save a newly trained model as the next version, write its scores to the log, return its number."""
    folder.mkdir(parents=True, exist_ok=True)
    number = len(list_versions(folder)) + 1                  # v1, v2, v3, ...
    joblib.dump(model, folder / f"v{number}.joblib")

    log = folder / "versions.csv"
    is_new_file = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:  # "a" = append: old versions stay
        writer = csv.writer(f)
        if is_new_file:
            writer.writerow(COLUMNS)
        writer.writerow([
            number,
            time.strftime("%Y-%m-%d %H:%M"),                 # e.g. 2026-12-22 10:30
            report["n_plants"], report["n_photos"], report["n_crops"], report["n_weeds"],
            report["new"]["weeds_caught"], report["new"]["crops_ok"],
            round(report["new"]["accuracy"], 3), round(report["baseline"]["accuracy"], 3),
        ])
    return number


def load_version(folder, number):
    """Load version `number`. Raises ValueError if there is no such version."""
    path = folder / f"v{number}.joblib"
    if not path.exists():
        raise ValueError(f"There is no model version {number}.")
    return joblib.load(path)


def get_active(folder):
    """The number of the version in use, or None if no version was chosen yet."""
    path = folder / "active.txt"
    return int(path.read_text()) if path.exists() else None


def set_active(folder, number):
    """Remember which version is in use (survives a server restart)."""
    (folder / "active.txt").write_text(str(number))
