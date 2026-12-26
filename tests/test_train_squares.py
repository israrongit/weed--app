"""Tests for lesson 38: training on square labels (detector/train_squares.py)."""

import csv

import pytest

import squares
import train_squares

HEADER = (["photo_file", "original_name", "top", "left", "bottom", "right"]
          + squares.SQUARE_FEATURE_NAMES + ["my_label"])


def write_labels(path, photos, weeds_per_photo=8, wheat_per_photo=40):
    """Made-up square labels: weed squares have a high wide share, wheat squares a low one."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for photo in photos:
            for i in range(weeds_per_photo + wheat_per_photo):
                weed = i < weeds_per_photo
                wide = 0.6 + i * 0.005 if weed else 0.02 + i * 0.001
                features = [0.4, wide, 0.45, 0.55, 0.35, 0.3, 0.07]
                writer.writerow([photo, photo, 0, i * 100, 100, i * 100 + 100] + features
                                + ["weed" if weed else "wheat"])
    return path


def test_training_on_two_photos_tests_fairly_and_saves(tmp_path):
    labels = write_labels(tmp_path / "squares.csv", ["a.jpg", "b.jpg"])
    model, report = train_squares.train_squares(labels, tmp_path / "squares.joblib")
    assert (tmp_path / "squares.joblib").exists()
    assert report["squares"] == 96 and report["photos"] == 2
    assert report["baseline"]["weeds_caught"] == 0               # "always wheat" catches nothing
    assert report["new"]["weeds_caught"] == 16                   # an easy case: all caught
    assert list(model.predict([[0.4, 0.7, 0.45, 0.55, 0.35, 0.3, 0.07]])) == ["weed"]


def test_one_photo_is_not_enough(tmp_path):
    labels = write_labels(tmp_path / "squares.csv", ["a.jpg"])
    with pytest.raises(ValueError, match="at least 2"):
        train_squares.train_squares(labels, tmp_path / "squares.joblib")


def test_too_few_weed_squares_is_refused(tmp_path):
    labels = write_labels(tmp_path / "squares.csv", ["a.jpg", "b.jpg"], weeds_per_photo=3)
    with pytest.raises(ValueError, match="weed squares"):
        train_squares.train_squares(labels, tmp_path / "squares.joblib")


def test_score_counts_catches_and_false_alarms():
    import numpy as np
    truth = np.array(["weed", "weed", "wheat", "wheat"])
    said = np.array(["weed", "wheat", "weed", "wheat"])
    assert train_squares.score(truth, said) == {
        "weeds_caught": 1, "weeds": 2, "false_alarms": 1, "wheat": 2, "accuracy": 0.5}
