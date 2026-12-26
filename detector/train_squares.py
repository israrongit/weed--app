"""Lesson 38: train a forest on your square labels (my_square_labels.csv, made in lesson 37).

Same idea as train_my_model.py (lesson 13), but for squares: weed or wheat.
"""

import csv

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict

import squares

MIN_PHOTOS = 2          # the fair test holds one photo out, so we need at least 2
MIN_WEED_SQUARES = 10   # fewer weed examples than this can't teach the model much


def read_square_labels(labels_file):
    """CSV → X (7 numbers per square), y ("weed"/"wheat"), photos (which photo each square is from)."""
    with open(labels_file, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    X = np.array([[float(row[name]) for name in squares.SQUARE_FEATURE_NAMES] for row in rows])
    y = np.array([row["my_label"] for row in rows])
    photos = np.array([row["photo_file"] for row in rows])
    return X, y, photos


def count_per_photo(labels_file):
    """Lesson 39: [{"photo": ..., "squares": n, "weeds": n}] per photo, without training anything."""
    X, y, photos = read_square_labels(labels_file)
    return [{"photo": str(p), "squares": int((photos == p).sum()),
             "weeds": int(((photos == p) & (y == "weed")).sum())} for p in sorted(set(photos))]


def new_forest():
    """The forest for squares.

    class_weight="balanced": weed squares are rare (about 1 in 7), so the forest could score
    well by almost always saying "wheat". "balanced" makes each weed square count as much as
    several wheat squares, so missing a weed costs as much as all the wheat squares together.
    min_samples_leaf=3: every final answer must rest on at least 3 squares. Without it, the
    weights do almost nothing, because each tree can memorise every single square.
    """
    return RandomForestClassifier(n_estimators=100, class_weight="balanced",
                                  min_samples_leaf=3, random_state=0)


def score(y, predicted):
    """How good are the answers? Weeds caught and false alarms matter more than accuracy."""
    is_weed, said_weed = (y == "weed"), (predicted == "weed")
    return {
        "weeds_caught": int((is_weed & said_weed).sum()),
        "weeds": int(is_weed.sum()),
        "false_alarms": int((~is_weed & said_weed).sum()),      # wheat called weed
        "wheat": int((~is_weed).sum()),
        "accuracy": float((y == predicted).mean()),
    }


def train_squares(labels_file, model_path):
    """Test fairly (each photo held out in turn), then train on everything and save.

    Returns (model, report). Raises ValueError with a friendly message if there are too few labels.
    """
    X, y, photos = read_square_labels(labels_file)
    n_photos = len(set(photos))
    n_weeds = int((y == "weed").sum())
    if n_photos < MIN_PHOTOS:
        raise ValueError(f"Squares saved on {n_photos} photo(s). Label at least {MIN_PHOTOS}, "
                         "so the model can be tested on a photo it hasn't seen.")
    if n_weeds < MIN_WEED_SQUARES:
        raise ValueError(f"Only {n_weeds} weed squares. Mark at least {MIN_WEED_SQUARES}.")

    # The fair test (lesson 16): for each photo, train on the OTHER photos, then answer this one
    held_out = cross_val_predict(new_forest(), X, y, groups=photos, cv=LeaveOneGroupOut())
    always_wheat = np.full(len(y), "wheat")                     # the baseline to beat
    report = {"squares": len(y), "photos": n_photos,
              "new": score(y, held_out), "baseline": score(y, always_wheat),
              # lesson 39: the same score for each photo on its own, to find the weak ones
              "per_photo": [dict(score(y[photos == p], held_out[photos == p]), photo=str(p))
                            for p in sorted(set(photos))]}

    model = new_forest().fit(X, y)                              # the real model: all labels
    joblib.dump(model, model_path)
    return model, report
