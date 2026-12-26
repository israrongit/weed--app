"""Tests for the web app (lessons 7, 11, 13, 14).

`client` is a pretend browser (see conftest.py) that works on temporary files,
so these tests never touch your real labels, models or uploads.
"""

import csv
import html
import re

import app as web_app


def upload(client, photo_path):
    """Helper: upload a photo like the "Find weeds" button does, return the page as text."""
    with open(photo_path, "rb") as f:
        response = client.post("/", data={"photo": (f, "field.png")},
                               content_type="multipart/form-data")
    assert response.status_code == 200
    return response.data.decode()


def answers_from_page(page):
    """Helper: build the form the correction table would send, with the model's answers selected."""
    form = dict(re.findall(r'<input type="hidden" name="(\w+)" value="(.*?)"', page))
    for number, label in re.findall(r'name="label_(\d+)" value="(\w+)"\s*checked', page):
        form[f"label_{number}"] = label
    return form


def saved_rows():
    """Helper: the rows in the (temporary) labels file, as dictionaries {column name: value}."""
    with open(web_app.LABELS_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --- Lesson 7: the page and the upload form ---

def test_home_page_has_the_upload_form(client):
    page = client.get("/").data.decode()

    assert 'type="file"' in page
    assert "Retrain model on my 0 labels" in page        # no labels in the temporary file yet


def test_upload_without_a_photo_shows_a_message(client):
    page = client.post("/", data={}, content_type="multipart/form-data").data.decode()

    assert "Please choose a photo first." in page
    assert "Retrain model on my 0 labels" in page        # lesson 14's bug fix: count on error pages too


def test_upload_of_a_text_file_is_refused(client, tmp_path):
    notes = tmp_path / "notes.txt"
    notes.write_text("not a photo")

    with open(notes, "rb") as f:
        page = client.post("/", data={"photo": (f, "notes.txt")},
                           content_type="multipart/form-data").data.decode()

    assert "Please upload a JPG, PNG or WebP photo." in page


def test_upload_shows_one_table_row_per_plant(client, photo):
    page = upload(client, photo)

    assert "Result:" in page
    assert len(re.findall(r'name="model_\d+"', page)) == 2        # 2 plants → 2 rows


# --- Lesson 11: saving labels ---

def test_saving_writes_one_row_per_plant_with_my_answer(client, photo):
    form = answers_from_page(upload(client, photo))
    form["label_1"] = "crop" if form["label_1"] == "weed" else "weed"   # correct plant #1

    page = client.post("/save", data=form).data.decode()

    assert "Saved 2 plants" in page and "(1 corrected)" in page
    rows = saved_rows()
    assert len(rows) == 2
    assert rows[0]["my_label"] == form["label_1"]         # my correction was saved


def test_saving_the_same_photo_twice_replaces_instead_of_duplicating(client, photo):
    form = answers_from_page(upload(client, photo))

    client.post("/save", data=form)
    client.post("/save", data=form)

    assert len(saved_rows()) == 2                         # still 2, not 4


def test_save_refuses_a_made_up_file_name(client):
    page = client.post("/save", data={"photo_name": "../app.py"}).data.decode()

    assert "Photo not found" in page                      # never trust what the browser sends


# --- Lessons 13 and 14: retraining and versions ---

def test_retrain_with_too_few_labels_explains_why(client):
    page = client.post("/retrain").data.decode()

    assert "No labels saved yet" in page


def test_retrain_saves_version_1_and_uses_it(client, enough_labels):
    old_model = web_app.model

    page = client.post("/retrain").data.decode()

    assert "Saved as version 1" in page
    assert web_app.model is not old_model                 # the app switched to the new model
    assert (web_app.VERSIONS_DIR / "v1.joblib").exists()
    assert (web_app.VERSIONS_DIR / "active.txt").read_text() == "1"


def test_switching_back_to_an_earlier_version(client, enough_labels):
    client.post("/retrain")                               # v1
    client.post("/retrain")                               # v2, now in use

    page = client.post("/use_version", data={"version": "1"}).data.decode()

    assert "Now using model version 1." in page
    assert (web_app.VERSIONS_DIR / "active.txt").read_text() == "1"


def test_use_version_refuses_nonsense(client):
    for bad in ["abc", "99", ""]:
        page = client.post("/use_version", data={"version": bad}).data.decode()
        # Jinja writes ' as &#39; in HTML (safety: lesson 7's "escaping"). unescape = read it like a browser.
        assert "That model version doesn't exist." in html.unescape(page)


# --- Lesson 16: labels per photo ---

def test_labels_page_without_labels_explains_why(client):
    page = client.get("/labels").data.decode()

    assert "No labels saved yet" in page


def test_labels_page_shows_one_row_per_photo(client, enough_labels):
    page = client.get("/labels").data.decode()

    assert "My labels per photo" in page
    for photo in ["photo0.jpg", "photo1.jpg", "photo2.jpg"]:   # the 3 made-up photos
        assert photo in page


def test_photo_report_counts_and_holds_each_photo_out(enough_labels):
    import train_my_model

    rows = train_my_model.photo_report(enough_labels)

    assert len(rows) == 3
    assert sum(row["crops"] for row in rows) == 15
    assert sum(row["weeds"] for row in rows) == 15
    for row in rows:
        assert 0 <= row["right"] <= row["plants"]


# --- Lesson 22: password ---

def test_every_page_needs_login(logged_out_client):
    for page in ["/", "/labels"]:
        response = logged_out_client.get(page)
        assert response.status_code == 302                     # 302 = "go somewhere else"
        assert response.headers["Location"].endswith("/login")

    response = logged_out_client.post("/retrain")              # changing things needs login too
    assert response.headers["Location"].endswith("/login")


def test_wrong_password_is_refused(logged_out_client):
    page = logged_out_client.post("/login", data={"password": "guess"}).data.decode()

    assert "Wrong password." in page
    assert logged_out_client.get("/").status_code == 302        # still not logged in


def test_right_password_logs_in_and_logout_logs_out(logged_out_client):
    from conftest import TEST_PASSWORD

    logged_out_client.post("/login", data={"password": TEST_PASSWORD})
    assert logged_out_client.get("/").status_code == 200        # 200 = "here is the page"

    logged_out_client.post("/logout")
    assert logged_out_client.get("/").status_code == 302


def test_login_page_explains_when_no_password_is_set(logged_out_client, tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "PASSWORD_FILE", tmp_path / "nothing_here.txt")

    page = logged_out_client.get("/login").data.decode()

    assert "No password set yet" in page and "set_password.py" in page


# --- Lesson 23: photo history ---

def test_each_upload_gets_its_own_file_and_history_row(client, photo):
    upload(client, photo)
    upload(client, photo)

    rows = web_app.read_history()
    assert len(rows) == 2
    assert rows[0]["photo_name"] != rows[1]["photo_name"]        # unique names, nothing overwritten
    for row in rows:
        assert (web_app.UPLOAD_DIR / row["photo_name"]).exists()
        assert row["original_name"] == "field.png"


def test_history_page_lists_photos_newest_first(client, photo):
    upload(client, photo)
    upload(client, photo)
    first, second = [row["photo_name"] for row in web_app.read_history()]

    page = client.get("/history").data.decode()

    assert page.index(second) < page.index(first)                # newest at the top


def test_open_an_old_photo_shows_its_result(client, photo):
    upload(client, photo)
    name = web_app.read_history()[0]["photo_name"]

    page = client.get(f"/photo/{name}").data.decode()

    assert "Result:" in page and f'value="{name}"' in page       # ready to correct and save


def test_open_refuses_photos_not_in_the_history(client):
    page = client.get("/photo/app.py").data.decode()

    assert "Photo not found." in page


# --- Lesson 24: labels belong to the unique photo, not to its file name ---

def test_two_photos_with_the_same_name_keep_their_own_labels(client, photo, tmp_path):
    from conftest import make_field_photo
    other = make_field_photo(tmp_path / "other.png", [(20, 20, 30), (90, 90, 30), (150, 220, 30)])
    # upload() sends both as "field.png": the same name, but different photos
    first_page = upload(client, photo)
    client.post("/save", data=answers_from_page(first_page))           # 2 plants
    second_page = upload(client, other)
    client.post("/save", data=answers_from_page(second_page))          # 3 plants

    rows = saved_rows()
    assert len(rows) == 5                                  # 2 + 3: the second save replaced nothing
    assert len({row["photo_file"] for row in rows}) == 2   # two different stored photos


def test_old_rows_without_photo_file_are_still_replaced_by_name(client, photo):
    # A labels file from before lesson 24: no photo_file column, 3 rows for "field.png"
    old_header = web_app.LABELS_HEADER[:-1]
    with open(web_app.LABELS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(old_header)
        for number in [1, 2, 3]:
            writer.writerow(["field.png", number] + [0.5] * 8 + ["weed", "weed"])
        writer.writerow(["another.jpg", 1] + [0.5] * 8 + ["crop", "crop"])

    client.post("/save", data=answers_from_page(upload(client, photo)))

    rows = saved_rows()
    assert [row["photo"] for row in rows] == ["another.jpg", "field.png", "field.png"]
    assert rows[0]["photo_file"] == ""                     # old row kept, new column left empty
    assert rows[1]["photo_file"] != ""                     # new rows know their stored photo


def test_training_treats_same_named_photos_as_different_photos(client, photo, tmp_path):
    import train_my_model
    from conftest import make_field_photo
    other = make_field_photo(tmp_path / "other.png", [(20, 20, 30), (150, 220, 30)])
    client.post("/save", data=answers_from_page(upload(client, photo)))
    client.post("/save", data=answers_from_page(upload(client, other)))

    X, y, old, groups = train_my_model.read_labels(web_app.LABELS_FILE)

    assert len(y) == 4 and len(set(groups)) == 2           # 2 photos, not 1 "field.png"


# --- Lesson 27: deleting photos ---

def test_delete_removes_the_photo_its_result_and_its_history_row(client, photo):
    upload(client, photo)
    upload(client, photo)
    first, second = [row["photo_name"] for row in web_app.read_history()]
    result = web_app.UPLOAD_DIR / f"{first.rsplit('.', 1)[0]}_result.png"
    assert result.exists()

    page = client.post("/delete", data={"photo_name": first}).data.decode()

    assert "Deleted" in page
    assert not (web_app.UPLOAD_DIR / first).exists() and not result.exists()
    assert [row["photo_name"] for row in web_app.read_history()] == [second]   # the other one stays
    assert (web_app.UPLOAD_DIR / second).exists()


def test_delete_keeps_the_saved_labels(client, photo):
    client.post("/save", data=answers_from_page(upload(client, photo)))
    name = web_app.read_history()[0]["photo_name"]

    client.post("/delete", data={"photo_name": name})

    assert len(saved_rows()) == 2                     # still there: training can still use them


def test_delete_refuses_names_not_in_the_history(client, photo):
    upload(client, photo)
    (web_app.UPLOAD_DIR / "keep_me.txt").write_text("not a photo of ours")

    page = client.post("/delete", data={"photo_name": "keep_me.txt"}).data.decode()

    assert "nothing was deleted" in page
    assert (web_app.UPLOAD_DIR / "keep_me.txt").exists()
    assert len(web_app.read_history()) == 1


def test_delete_cannot_be_done_with_a_link(client, photo):
    upload(client, photo)
    name = web_app.read_history()[0]["photo_name"]

    response = client.get(f"/delete?photo_name={name}")

    assert response.status_code == 405               # 405 = "this page doesn't accept GET"
    assert (web_app.UPLOAD_DIR / name).exists()


# --- Lesson 30: photo size and orientation ---

def upload_picture(client, picture, name, **save_options):
    """Helper: save a Pillow picture to a file, upload it, return (page, stored photo path)."""
    path = web_app.UPLOAD_DIR.parent / name
    picture.save(path, **save_options)
    with open(path, "rb") as f:
        page = client.post("/", data={"photo": (f, name)},
                           content_type="multipart/form-data").data.decode()
    stored = web_app.UPLOAD_DIR / web_app.read_history()[-1]["photo_name"]
    return page, stored


def test_big_photos_are_shrunk_keeping_their_shape(client):
    from PIL import Image
    big = Image.new("RGB", (4000, 3000), (120, 95, 70))          # phone-sized, 4:3

    page, stored = upload_picture(client, big, "big.jpg")

    assert Image.open(stored).size == (1600, 1200)                # longest side 1600, still 4:3


def test_sideways_phone_photos_are_turned_upright(client):
    from PIL import Image
    sideways = Image.new("RGB", (800, 600), (120, 95, 70))
    exif = sideways.getexif()
    exif[0x0112] = 6                                              # "turn me 90°", as phones write it

    page, stored = upload_picture(client, sideways, "phone.jpg", exif=exif)

    assert Image.open(stored).size == (600, 800)                  # really turned now


def test_normal_photos_are_not_changed(client):
    from PIL import Image
    normal = Image.new("RGB", (1000, 700), (120, 95, 70))
    original = web_app.UPLOAD_DIR.parent / "normal.jpg"
    normal.save(original)

    page, stored = upload_picture(client, normal, "normal.jpg")

    assert stored.read_bytes() == original.read_bytes()           # byte for byte the same file


def test_small_photos_get_a_warning(client, photo):
    page = upload(client, photo)                                   # the 300x200 test photo

    assert "Small photo (300×200 pixels)" in page


# --- Lesson 31: removing the labels of one photo ---

def test_remove_labels_removes_only_that_photo_and_keeps_a_copy(client, enough_labels):
    before = enough_labels.read_text(encoding="utf-8")

    page = client.post("/remove_labels", data={"key": "photo0.jpg"}).data.decode()

    assert "Removed 10 labels" in html.unescape(page)
    photos_left = {row["photo"] for row in saved_rows()}
    assert photos_left == {"photo1.jpg", "photo2.jpg"}              # the other photos are untouched
    copies = list(web_app.LABEL_BACKUP_DIR.glob("my_labels-*.csv"))
    assert len(copies) == 1
    assert copies[0].read_text(encoding="utf-8") == before          # the copy = the file BEFORE


def test_remove_labels_refuses_unknown_photos(client, enough_labels):
    before = enough_labels.read_text(encoding="utf-8")

    page = client.post("/remove_labels", data={"key": "not-a-photo.jpg"}).data.decode()

    assert "nothing was removed" in page
    assert enough_labels.read_text(encoding="utf-8") == before      # file unchanged
    assert not web_app.LABEL_BACKUP_DIR.exists()                    # and no copy needed


def test_remove_labels_cannot_be_done_with_a_link(client, enough_labels):
    assert client.get("/remove_labels?key=photo0.jpg").status_code == 405
    assert len(saved_rows()) == 30


def test_labels_page_has_a_remove_button_per_photo(client, enough_labels):
    page = client.get("/labels").data.decode()

    assert page.count("Remove labels</button>") == 3


def test_quick_removals_never_overwrite_each_others_safety_copy(client, enough_labels):
    # Found with real use: two removals in the same second wrote the SAME copy name
    client.post("/remove_labels", data={"key": "photo0.jpg"})
    client.post("/remove_labels", data={"key": "photo1.jpg"})

    copies = list(web_app.LABEL_BACKUP_DIR.glob("my_labels-*.csv"))
    assert len(copies) == 2                                           # one copy per removal


# --- Lesson 35: several photos at once ---

def upload_many(client, files):
    """Helper: send several files in ONE form, like choosing them with Ctrl + click."""
    data = {"photo": [(open(path, "rb"), name) for path, name in files]}
    try:
        return client.post("/", data=data, content_type="multipart/form-data").data.decode()
    finally:
        for f, name in data["photo"]:
            f.close()


def test_several_photos_are_all_stored_and_listed(client, photo, tmp_path):
    from conftest import make_field_photo
    other = make_field_photo(tmp_path / "other.png", [(20, 20, 30), (150, 220, 30)])

    page = upload_many(client, [(photo, "a.png"), (other, "b.png"), (photo, "c.png")])

    assert "Uploaded 3 photos" in page and "My photos" in page        # lands on the list
    rows = web_app.read_history()
    assert [row["original_name"] for row in rows] == ["a.png", "b.png", "c.png"]
    for row in rows:                                                   # each one analysed and drawn
        stem = row["photo_name"].rsplit(".", 1)[0]
        assert (web_app.UPLOAD_DIR / f"{stem}_result.png").exists()


def test_wrong_files_among_several_are_skipped_not_fatal(client, photo, tmp_path):
    notes = tmp_path / "notes.txt"
    notes.write_text("not a photo")

    page = upload_many(client, [(photo, "a.png"), (notes, "notes.txt"), (photo, "b.png")])

    assert "Uploaded 2 photos" in page
    assert "Skipped" in page and "notes.txt" in page
    assert len(web_app.read_history()) == 2


def test_one_photo_still_shows_its_result_right_away(client, photo):
    page = upload_many(client, [(photo, "only.png")])

    assert "Result:" in page and "Correct the model" in page
