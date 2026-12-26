"""Train a model on your own labels (lesson 12's steps as one reusable function, lesson 13).

Used by the web app's "Retrain model" button. Lesson 12's notebook explains every step.
"""

import csv

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_predict, GroupKFold, LeaveOneGroupOut

import weed_detector

MIN_PER_CLASS = 10     # at least this many crops AND weeds
MIN_PHOTOS = 2         # cross-validation needs at least 2 photos


def photo_key(row):
    """Which photo a label row belongs to (lesson 24).

    New rows have "photo_file": the unique stored name, e.g. 20261222-093015-a3f9.jpg.
    Older rows don't, so for them your own file name ("photo") is all we have.
    """
    return row.get("photo_file") or row["photo"]


def read_labels(labels_file):
    """Read my_labels.csv → X (features), y (your labels), old (old model's labels), groups (photos).

    If a plant appears twice (same photo + plant number), the last row wins.
    """
    latest = {}
    with open(labels_file, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            latest[(photo_key(row), row["plant_number"])] = row
    rows = list(latest.values())

    X = np.array([[float(row[name]) for name in weed_detector.FEATURE_NAMES] for row in rows])
    y = np.array([row["my_label"] for row in rows])
    old = np.array([row["model_label"] for row in rows])
    groups = np.array([photo_key(row) for row in rows])
    return X, y, old, groups


def photo_display_names(labels_file):
    """{photo key: name to show}. Your file name, plus the upload time for new-style rows,
    so two different photos both called "image.jpg" can be told apart on the page."""
    names = {}
    with open(labels_file, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = photo_key(row)
            names[key] = row["photo"] if key == row["photo"] else f"{row['photo']} ({key[:15]})"
    return names


def score(true_labels, predicted_labels):
    """Weeds caught, crops OK and accuracy, as a small dictionary."""
    return {
        "weeds_caught": int(np.sum((true_labels == "weed") & (predicted_labels == "weed"))),
        "crops_ok": int(np.sum((true_labels == "crop") & (predicted_labels == "crop"))),
        "accuracy": float(np.mean(true_labels == predicted_labels)),
    }


def photo_report(labels_file):
    """Lesson 16: one row per photo → how many crops/weeds you labelled there, and how many
    plants of that photo a model gets right when it learned from all your OTHER photos.

    Returns a list of dictionaries, photos with the most labels first.
    Raises ValueError if there are no labels yet.
    """
    if not labels_file.exists():
        raise ValueError("No labels saved yet. Correct some photos and click Save my labels first.")

    X, y, old, groups = read_labels(labels_file)
    photos = sorted(set(groups))

    # "Leave one photo out": for each photo, train on all the other photos, then check this one.
    # Needs at least 2 photos and both labels; otherwise there is nothing fair to check with.
    if len(photos) >= 2 and len(set(y)) == 2:
        held_out = cross_val_predict(RandomForestClassifier(n_estimators=100, random_state=0),
                                     X, y, cv=LeaveOneGroupOut(), groups=groups)
    else:
        held_out = None

    names = photo_display_names(labels_file)
    rows = []
    for photo in photos:
        mine = groups == photo                 # True for this photo's plants, False for the others
        rows.append({
            "key": photo,                       # lesson 31: which rows to remove (photo_key)
            "photo": names[photo],
            "plants": int(np.sum(mine)),
            "crops": int(np.sum(y[mine] == "crop")),
            "weeds": int(np.sum(y[mine] == "weed")),
            "right": None if held_out is None else int(np.sum(held_out[mine] == y[mine])),
        })
    rows.sort(key=lambda row: row["plants"], reverse=True)
    return rows


def train_from_labels(labels_file, model_path):
    """Train a forest on all labels in labels_file, save it to model_path, and report how good it is.

    Raises ValueError with a friendly message if there aren't enough labels yet.
    Returns (model, report). report is a dictionary with the counts and the three scores.
    """
    if not labels_file.exists():
        raise ValueError("No labels saved yet. Correct some photos and click Save my labels first.")

    X, y, old, groups = read_labels(labels_file)
    n_photos = len(set(groups))
    n_crops = int(np.sum(y == "crop"))
    n_weeds = int(np.sum(y == "weed"))

    if n_photos < MIN_PHOTOS or n_crops < MIN_PER_CLASS or n_weeds < MIN_PER_CLASS:
        raise ValueError(f"Not enough labels yet: you have {n_photos} photos, {n_crops} crops and "
                         f"{n_weeds} weeds. You need at least {MIN_PHOTOS} photos and "
                         f"{MIN_PER_CLASS} crops and {MIN_PER_CLASS} weeds.")

    # Honest check: grouped cross-validation (lesson 10), so a photo is never in training and checking at once
    honest = cross_val_predict(
        RandomForestClassifier(n_estimators=100, random_state=0),
        X, y,
        cv=GroupKFold(n_splits=min(5, n_photos)),
        groups=groups,
    )
    most_common = "weed" if n_weeds >= n_crops else "crop"

    # The final model learns from ALL labels, then gets saved
    model = RandomForestClassifier(n_estimators=100, random_state=0)
    model.fit(X, y)
    joblib.dump(model, model_path)

    report = {
        "n_plants": len(y), "n_photos": n_photos, "n_crops": n_crops, "n_weeds": n_weeds,
        "new": score(y, honest),                                  # new model, on photos it didn't see
        "old": score(y, old),                                     # what the old model had said
        "baseline": score(y, np.array([most_common] * len(y))),   # always the most common answer
        "baseline_name": f"always {most_common}",
    }
    return model, report
