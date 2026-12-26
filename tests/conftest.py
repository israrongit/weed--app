"""Shared setup for all tests (lesson 15).

pytest reads this file automatically. Functions marked @pytest.fixture are "fixtures":
helpers that a test asks for just by naming them as an input, e.g.  def test_x(client): ...
"""

import csv
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from werkzeug.security import generate_password_hash

# Let the tests import our code, just like app.py does (lesson 7)
PROJECT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT / "detector"))
sys.path.insert(0, str(PROJECT / "web"))

import weed_detector  # noqa: E402
import app as web_app  # noqa: E402  (importing loads the real model once; tests never change it)

TEST_PASSWORD = "test-password-123"     # only for the tests, never your real password


def make_field_photo(path, squares):
    """Save a fake top-down photo: brown soil with green squares as "plants".

    squares: list of (top, left, size). Returns the path.
    """
    picture = np.zeros((200, 300, 3), dtype=np.uint8)
    picture[:] = (120, 95, 70)                                    # brown soil (lesson 1)
    for top, left, size in squares:
        picture[top:top + size, left:left + size] = (50, 160, 40)   # bright green plant
    Image.fromarray(picture).save(path)
    return path


@pytest.fixture
def photo(tmp_path):
    """A fake photo with 2 separate plants. tmp_path = a new empty folder pytest makes for each test."""
    return make_field_photo(tmp_path / "field.png", [(30, 30, 40), (100, 180, 50)])


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A test browser for the web app, wired to TEMPORARY files instead of the real ones.

    monkeypatch.setattr(...) swaps a setting for this one test, and puts the real value back
    afterwards, even if the test fails. So your real labels, models and uploads are never touched.
    """
    models = tmp_path / "models"
    models.mkdir()
    shutil.copy(web_app.MY_MODEL_PATH, models / "my_forest.joblib")

    monkeypatch.setattr(web_app, "LABELS_FILE", tmp_path / "my_labels.csv")
    monkeypatch.setattr(web_app, "MY_MODEL_PATH", models / "my_forest.joblib")
    monkeypatch.setattr(web_app, "VERSIONS_DIR", models / "versions")
    monkeypatch.setattr(web_app, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(web_app, "HISTORY_FILE", tmp_path / "uploads" / "history.csv")   # lesson 23
    monkeypatch.setattr(web_app, "LABEL_BACKUP_DIR", tmp_path / "backups")               # lesson 31
    monkeypatch.setattr(web_app, "SQUARE_LABELS_FILE", tmp_path / "my_square_labels.csv")  # lesson 37
    monkeypatch.setattr(web_app, "SQUARE_MODEL_PATH", models / "square_forest.joblib")     # lesson 39
    monkeypatch.setattr(web_app, "model", web_app.model)   # retrain replaces it → restored after the test
    (tmp_path / "uploads").mkdir()

    # Lesson 22: a temporary password, and log in, so every test starts on the real pages
    password_file = tmp_path / "password_hash.txt"
    password_file.write_text(generate_password_hash(TEST_PASSWORD))
    monkeypatch.setattr(web_app, "PASSWORD_FILE", password_file)

    browser = web_app.app.test_client()
    browser.post("/login", data={"password": TEST_PASSWORD})
    return browser


@pytest.fixture
def logged_out_client(client):
    """Same temporary setup, but without the login cookie (lesson 22)."""
    return web_app.app.test_client()


@pytest.fixture
def enough_labels(tmp_path):
    """Write a made-up labels file with enough labels to train: 3 photos, 15 crops + 15 weeds.

    Crops are made big and weeds small, so the numbers differ and a model has something to learn.
    """
    path = tmp_path / "my_labels.csv"
    rng = np.random.default_rng(0)                    # fixed "random" numbers → same file every time
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(web_app.LABELS_HEADER)
        for i in range(30):
            label = "crop" if i % 2 == 0 else "weed"
            area = 3000 if label == "crop" else 400
            features = [area + rng.integers(0, 200)] + list(rng.random(7).round(3))
            writer.writerow([f"photo{i % 3}.jpg", i + 1] + features + ["weed", label])
    return path
