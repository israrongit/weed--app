"""Tests for lesson 37: labelling squares in the web app (/squares and /save_squares)."""

import csv

import app as web_app


def upload(client, photo_path):
    """Upload a photo like the "Find weeds" button, return its stored name."""
    with open(photo_path, "rb") as f:
        client.post("/", data={"photo": (f, "field.png")}, content_type="multipart/form-data")
    return web_app.read_history()[-1]["photo_name"]


def saved_square_rows():
    with open(web_app.SQUARE_LABELS_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_page_shows_one_tick_box_per_square_with_plants(client, photo):
    # the fake photo is 200 x 300: 6 squares, and the 2 green plants touch 3 of them
    name = upload(client, photo)
    page = client.get(f"/squares/{name}").data.decode()
    assert page.count('type="checkbox"') == 3
    assert "Not saved yet" in page


def test_saving_marks_ticked_squares_weed_and_the_rest_wheat(client, photo):
    name = upload(client, photo)
    page = client.post("/save_squares", data={"photo_name": name, "weed_1": "on"}).data.decode()
    rows = saved_square_rows()
    assert [r["my_label"] for r in rows] == ["wheat", "weed", "wheat"]
    assert rows[1]["photo_file"] == name and rows[1]["original_name"] == "field.png"
    assert "1 weed, 2 wheat" in page
    assert page.count(" checked>") == 1         # the saved weed square shows as ticked again


def test_saving_the_same_photo_twice_replaces_its_squares(client, photo):
    name = upload(client, photo)
    client.post("/save_squares", data={"photo_name": name, "weed_0": "on"})
    client.post("/save_squares", data={"photo_name": name, "weed_2": "on"})
    rows = saved_square_rows()
    assert len(rows) == 3
    assert [r["my_label"] for r in rows] == ["wheat", "wheat", "weed"]


def test_other_photos_squares_are_kept(client, photo):
    first = upload(client, photo)
    second = upload(client, photo)
    client.post("/save_squares", data={"photo_name": first, "weed_0": "on"})
    client.post("/save_squares", data={"photo_name": second})
    assert [r["photo_file"] for r in saved_square_rows()] == [first] * 3 + [second] * 3


def test_square_pages_refuse_unknown_photos(client):
    assert "Photo not found" in client.get("/squares/made-up.jpg").data.decode()
    page = client.post("/save_squares", data={"photo_name": "made-up.jpg"}).data.decode()
    assert "Photo not found" in page
    assert not web_app.SQUARE_LABELS_FILE.exists()
    assert client.get("/save_squares").status_code == 405     # saving is POST only


# --- Lesson 39: the square model page ---------------------------------------------
from test_train_squares import write_labels   # noqa: E402  (made-up square labels, 2 photos)


def test_square_model_page_without_squares_explains_what_to_do(client):
    page = client.get("/square_model").data.decode()
    assert "No squares saved yet" in page


def test_retrain_squares_with_too_few_photos_says_why(client, photo):
    name = upload(client, photo)
    client.post("/save_squares", data={"photo_name": name, "weed_0": "on"})
    page = client.post("/retrain_squares").data.decode()
    assert "at least 2" in page
    assert not web_app.SQUARE_MODEL_PATH.exists()


def test_retrain_squares_shows_the_fair_test_and_saves_the_model(client):
    write_labels(web_app.SQUARE_LABELS_FILE, ["a.jpg", "b.jpg"])
    page = client.post("/retrain_squares").data.decode()
    assert web_app.SQUARE_MODEL_PATH.exists()
    assert "Fair test" in page
    assert "16 / 16" in page                    # weeds caught overall (an easy made-up case)
    assert page.count("8 / 8") == 2             # ...and per photo
    assert "a.jpg" in page and "b.jpg" in page  # not in the history → stored name shown


# --- Lesson 40: the Wheat weeds page -------------------------------------------------
def test_wheat_page_without_a_model_says_what_to_do(client, photo):
    name = upload(client, photo)
    assert "Retrain squares first" in client.get(f"/wheat/{name}").data.decode()


def test_wheat_page_shows_the_models_weed_squares(client, photo):
    write_labels(web_app.SQUARE_LABELS_FILE, ["a.jpg", "b.jpg"])
    client.post("/retrain_squares")
    name = upload(client, photo)
    page = client.get(f"/wheat/{name}").data.decode()
    assert "Weeds in wheat: field.png" in page
    assert "with a weed" in page
    assert "Photo not found" in client.get("/wheat/made-up.jpg").data.decode()
