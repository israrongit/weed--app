r"""Weed app: upload a photo, see boxes, correct the answers, retrain and pick model versions (lessons 7-14).

Run it from the weed-app folder:
    .venv\Scripts\python.exe web\app.py
Then open http://127.0.0.1:5000 in your browser. Stop it with Ctrl + C.
"""

import csv
import logging
import secrets
import shutil
import sys
import time
from pathlib import Path

import joblib
from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash   # comes with Flask (lesson 22)

# --- Find our detector (lesson 6) ---------------------------------------------
# app.py lives in weed-app/web/, the detector in weed-app/detector/.
# Adding that folder to sys.path lets Python find weed_detector.py when we import it.
WEB_DIR = Path(__file__).parent
DETECTOR_DIR = WEB_DIR.parent / "detector"
sys.path.insert(0, str(DETECTOR_DIR))
import weed_detector  # noqa: E402  (must come after the sys.path line above)
import train_my_model  # noqa: E402  (lesson 13: training as a reusable function)
import model_versions  # noqa: E402  (lesson 14: keep every retrained model)
import drawing  # noqa: E402  (lesson 33: the boxes picture)
import photo_store  # noqa: E402  (lesson 33: preparing photos + history.csv)
import squares  # noqa: E402  (lesson 36: wheat photos cut into squares)
import train_squares  # noqa: E402  (lesson 38: training on square labels)

# --- Load the trained model ONCE, when the server starts ----------------------
# Lesson 8: switched from the single tree (weed_tree.joblib) to the random forest.
# Lesson 12: switched to the forest trained on YOUR labels (my_forest.joblib).
# To go back to the CWFID carrot model: use "weed_forest.joblib" and WEED_THRESHOLD = 0.65.
# Lesson 13: the "Retrain model" button overwrites MY_MODEL_PATH and replaces `model` in memory.
# Lesson 14: every retrain is also kept as a numbered version in VERSIONS_DIR.
#           my_forest.joblib is always a copy of the version in use.
MY_MODEL_PATH = DETECTOR_DIR / "models" / "my_forest.joblib"
VERSIONS_DIR = DETECTOR_DIR / "models" / "versions"
model = joblib.load(MY_MODEL_PATH)

# --- Where uploaded photos and results are stored -----------------------------
UPLOAD_DIR = WEB_DIR / "static" / "uploads"     # files in static/ can be shown in the browser
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED = {".jpg", ".jpeg", ".png", ".webp"}     # photo types we accept
# Lesson 30: photo size. Plant measurements (like area) depend on the number of pixels, so
# very different sizes confuse the model, and huge photos are slow.
MAX_SIDE = 1600     # bigger photos are shrunk to this (longest side), close to the CWFID photos
SMALL_SIDE = 600    # smaller photos get a warning: most plants are too few pixels to be found
# Lesson 23: one row per upload, so old photos aren't lost (it sits next to the photos)
HISTORY_FILE = UPLOAD_DIR / "history.csv"

# --- Lesson 11: where your own labels are saved -------------------------------
LABELS_FILE = DETECTOR_DIR / "data" / "my_labels.csv"
LABEL_BACKUP_DIR = WEB_DIR.parent / "backups"     # lesson 31: safety copies before removing labels
LABELS_HEADER = (["photo", "plant_number"] + weed_detector.FEATURE_NAMES
                 + ["model_label", "my_label",
                    "photo_file"])   # lesson 24: the unique stored name, so equal file names can't mix

# Lesson 37: labels for SQUARES (wheat), a separate file: squares and plants are different things
SQUARE_LABELS_FILE = DETECTOR_DIR / "data" / "my_square_labels.csv"
SQUARE_LABELS_HEADER = (["photo_file", "original_name", "top", "left", "bottom", "right"]
                        + squares.SQUARE_FEATURE_NAMES + ["my_label"])
SQUARE_MODEL_PATH = DETECTOR_DIR / "models" / "square_forest.joblib"   # lesson 39

SURE = 0.8    # lesson 9: below this confidence, a plant is shown as "unsure" (yellow)
WEED_THRESHOLD = 0.5    # lesson 12: simple majority for my_forest (0.65 was chosen for the CWFID model)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024   # refuse uploads bigger than 16 MB

# --- Lesson 29: the app's diary (log) -----------------------------------------------------
# log.info("...") writes one line about what happened. WHERE the lines go is decided once,
# by set_up_logging(), when a server starts. Until then (e.g. in the tests), no file is written.
log = logging.getLogger("weedapp")
LOG_FILE = WEB_DIR.parent / "logs" / "app.log"


def set_up_logging(log_file=LOG_FILE):
    """Send all log lines (ours, Flask's errors, waitress's) to log_file AND the terminal."""
    log_file.parent.mkdir(exist_ok=True)
    line_format = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s")   # time, level, text
    to_file = logging.FileHandler(log_file, encoding="utf-8")
    to_screen = logging.StreamHandler()
    root = logging.getLogger()                   # the "root" logger: every logger passes lines up to it
    root.setLevel(logging.INFO)                  # INFO and more serious: WARNING, ERROR
    for handler in (to_file, to_screen):
        handler.setFormatter(line_format)
        root.addHandler(handler)
    return to_file, to_screen


# Lesson 29: when a route crashes, show a friendly page instead of a bare "Internal Server Error".
# Flask has ALREADY written the full error (the "traceback") to the log before this runs.
# (The debug server, app.py, shows its own detailed error page instead.)
@app.errorhandler(500)
def server_error(error):
    return render_template("index.html", error="Sorry, something went wrong. The details were "
                           "written to logs/app.log: please send me the last lines."), 500

# --- Lesson 22: password -------------------------------------------------------
# The secret key signs the login cookie, so nobody can fake "logged in" without knowing it.
# A new random key on every start → restarting the server logs everyone out (simple and safe).
app.secret_key = secrets.token_hex(32)
# Only the HASH of the password is stored, never the password. Made by web/set_password.py.
PASSWORD_FILE = WEB_DIR / "password_hash.txt"


@app.before_request
def require_login():
    """Runs before EVERY request. Not logged in → send the browser to the login page."""
    if request.endpoint != "login" and not session.get("logged_in"):
        return redirect(url_for("login"))
    return None        # None = carry on to the page that was asked for


@app.route("/login", methods=["GET", "POST"])
def login():
    if not PASSWORD_FILE.exists():
        return render_template("login.html", error="No password set yet. In the weed-app folder, run: "
                                                   ".venv\\Scripts\\python.exe web\\set_password.py")
    if request.method == "GET":
        return render_template("login.html")

    # Hash what was typed the same way, and compare it with the stored hash
    stored_hash = PASSWORD_FILE.read_text().strip()
    if check_password_hash(stored_hash, request.form.get("password", "")):
        session["logged_in"] = True                # Flask puts this in the signed cookie
        log.info("Login from %s", request.remote_addr)
        return redirect(url_for("home"))
    # WARNING: worth noticing. Never write the typed password into the log!
    log.warning("Wrong password from %s", request.remote_addr)
    return render_template("login.html", error="Wrong password.")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()                                # forget "logged in"
    return redirect(url_for("login"))


# Lesson 14: a "context processor" adds values to EVERY page automatically,
# so no route can forget them (before, error pages showed an empty label count).
@app.context_processor
def values_for_every_page():
    versions = model_versions.list_versions(VERSIONS_DIR)
    for v in versions:
        # True if this version did better than "always the most common answer" (lesson 4)
        v["beats_baseline"] = float(v["accuracy"]) > float(v["baseline_accuracy"])
    return {
        "n_saved": count_saved_labels(),
        "versions": versions,
        "active_version": model_versions.get_active(VERSIONS_DIR),
    }


def is_sure(plant):
    """True if enough of the model's votes agree (lesson 8: sure answers are right far more often)."""
    return plant["confidence"] >= SURE


def count_saved_labels():
    """How many labelled plants are in my_labels.csv so far (0 if the file doesn't exist yet)."""
    if not LABELS_FILE.exists():
        return 0
    with open(LABELS_FILE, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.reader(f)) - 1      # every line is one plant, minus the header


# A "route": when the browser asks for the address "/", Flask runs this function.
# GET = the browser just wants the page. POST = the browser is sending us a form (the photo).
@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "GET":
        return render_template("index.html")

    # --- POST: one or more photos were sent ---
    # Lesson 35: getlist() gives ALL files chosen in the form ("multiple" in index.html).
    # An empty form still sends one "file" without a name, so we drop those.
    uploads = [u for u in request.files.getlist("photo") if u.filename]   # "photo" = the form's name
    if not uploads:
        return render_template("index.html", error="Please choose a photo first.")

    if len(uploads) == 1:                      # one photo: show its result right away, as before
        upload = uploads[0]
        if not is_allowed(upload.filename):
            return render_template("index.html", error="Please upload a JPG, PNG or WebP photo.")
        photo_path, size_note = store_upload(upload)
        page, counts = result_page(photo_path, original_name=upload.filename, with_counts=True,
                                   message=size_note)
        record_upload(photo_path.name, upload.filename, counts)
        return page

    # Lesson 35: several photos. Analyse each one, then list them all on My photos,
    # where you can Open them one by one to label them.
    done, skipped, small = [], [], []
    for upload in uploads:
        if not is_allowed(upload.filename):
            skipped.append(upload.filename)    # e.g. a .txt chosen by mistake: skip it, go on
            continue
        photo_path, size_note = store_upload(upload)
        plants, counts, result_name = analyse_photo(photo_path)
        record_upload(photo_path.name, upload.filename, counts)
        done.append(upload.filename)
        if size_note:
            small.append(upload.filename)

    message = f"Uploaded {len(done)} photos. Open each one below to check and label it."
    if small:
        message += f" {len(small)} of them are small photos (lesson 30): full-size photos label better."
    error = f"Skipped (not a JPG, PNG or WebP photo): {', '.join(skipped)}" if skipped else None
    return history(message=message, error=error)


def is_allowed(file_name):
    """True if the file name ends in a photo type we accept."""
    return Path(file_name).suffix.lower() in ALLOWED


def store_upload(upload):
    """Save one uploaded file under a new unique name, and get it ready. Returns (path, note)."""
    # Lesson 23: give every upload its OWN name, so nothing is overwritten:
    # date + time + 4 random characters (two uploads in the same second still differ),
    # e.g. "20261222-093015-a3f9.jpg". We never use your file name on disk: it could
    # contain anything, like "../app.py".
    extension = Path(upload.filename).suffix.lower()
    unique_name = f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}{extension}"
    photo_path = UPLOAD_DIR / unique_name
    upload.save(photo_path)
    size_note = photo_store.prepare_photo(photo_path, MAX_SIDE, SMALL_SIDE)   # lesson 30
    return photo_path, size_note


def record_upload(photo_name, original_name, counts):
    """Write the upload into history.csv and the diary (lessons 23, 29)."""
    photo_store.add_to_history(HISTORY_FILE, photo_name, original_name, counts)
    log.info("Upload %r as %s: %d weeds, %d crops, %d unsure", original_name, photo_name,
             counts["weeds"], counts["crops"], counts["unsure"])


# Lesson 33: app.py decides WHERE the history file is; photo_store decides HOW to read it.
# These two small helpers fill in HISTORY_FILE, so the routes stay short.
def read_history():
    return photo_store.read_history(HISTORY_FILE)


def find_in_history(photo_name):
    return photo_store.find_in_history(HISTORY_FILE, photo_name)


def analyse_photo(photo_path):
    """Detect the plants, draw the result picture and count them. Returns (plants, counts, result_name).

    Used for every photo, also when several are uploaded at once (lesson 35).
    """
    # 1. Run the detector from lesson 6: photo in → plants out
    plants = weed_detector.detect(photo_path, model, weed_threshold=WEED_THRESHOLD)

    # 2. Draw the boxes into a new picture, named after the photo (lesson 23),
    #    e.g. 20261222-093015-a3f9.jpg → 20261222-093015-a3f9_result.png
    result_name = f"{photo_path.stem}_result.png"
    drawing.draw_boxes(photo_path, plants, UPLOAD_DIR / result_name, SURE)
    counts = {"weeds": sum(is_sure(p) and p["label"] == "weed" for p in plants),
              "crops": sum(is_sure(p) and p["label"] == "crop" for p in plants),
              "unsure": sum(not is_sure(p) for p in plants)}
    return plants, counts, result_name


def result_page(photo_path, original_name, chosen=None, message=None, with_counts=False):
    """Analyse an uploaded photo and build the result page with the picture and correction table.

    Used after uploading, after saving and when opening an old photo (lesson 23).
    chosen: your saved answers {plant number: "crop" or "weed"}, pre-selected in the table.
            None = pre-select the model's answers.
    with_counts: also return the weed/crop/unsure counts (for the history).
    """
    # 1 + 2. Find the plants, draw the boxes, count them
    plants, counts, result_name = analyse_photo(photo_path)

    # 3. One row per plant for the correction table (lesson 11)
    chosen = chosen or {}
    table = [{"number": number,
              "label": p["label"],
              "percent": round(p["confidence"] * 100),
              "sure": is_sure(p),
              "chosen": chosen.get(number, p["label"]),   # your saved answer, or else the model's
              "box": ",".join(str(int(v)) for v in p["box"])}   # lesson 25: "top,left,bottom,right" for clicks
             for number, p in enumerate(plants, start=1)]

    # 4. Send back the page, with the result picture, the counts and the table
    page = render_template(
        "index.html",
        result_image=f"uploads/{result_name}",
        version=int(time.time()),      # makes the browser fetch the new picture, not an old copy
        n_weeds=counts["weeds"],
        n_crops=counts["crops"],
        n_unsure=counts["unsure"],
        sure_percent=int(SURE * 100),
        table=table,
        photo_name=photo_path.name,    # e.g. "20261222-093015-a3f9.jpg": which file to measure again when saving
        original_name=original_name,   # the name on your computer, stored with the labels
        message=message,
    )
    if with_counts:
        return page, counts
    return page


# Lesson 11: a second route. The correction table sends its answers here.
@app.route("/save", methods=["POST"])
def save():
    # Which uploaded photo do these labels belong to? Only accept photos in the history (lesson 23).
    photo_name = request.form.get("photo_name", "")
    photo_path = UPLOAD_DIR / photo_name
    history_row = find_in_history(photo_name)
    if history_row is None or not photo_path.exists():
        return render_template("index.html", error="Photo not found. Please upload it again.")

    # The server remembers nothing between requests, so we find the plants again.
    # Same photo + same code → same plants in the same order, so number 3 is still plant 3.
    rgb = weed_detector.load_photo(photo_path)
    plants = weed_detector.find_plants(rgb)

    # Lesson 24: your file name comes from OUR history, not from a hidden field the browser sends
    original_name = history_row["original_name"]
    rows = []
    chosen = {}                 # your answers, to show them again on the page after saving
    corrections = 0
    for number, plant in enumerate(plants, start=1):
        my_label = request.form.get(f"label_{number}")        # what you chose in the table
        model_label = request.form.get(f"model_{number}")     # what the model had said
        if my_label not in ("crop", "weed"):
            continue                                          # no answer for this plant → skip
        features = weed_detector.plant_features(plant, rgb)
        values = ([original_name, number] + [round(float(x), 4) for x in features]
                  + [model_label, my_label, photo_name])
        rows.append(dict(zip(LABELS_HEADER, values)))         # {"photo": ..., "plant_number": ..., ...}
        chosen[number] = my_label
        if my_label != model_label:
            corrections += 1

    def is_this_photo(row):
        """Does this saved row belong to the photo we're saving now? (lesson 24)"""
        if row.get("photo_file"):                    # new rows: compare the unique stored name
            return row["photo_file"] == photo_name
        return row["photo"] == original_name         # older rows have no unique name: compare names

    # Keep the saved rows of all OTHER photos. Rows of THIS photo are left out, so saving the
    # same photo again REPLACES its old labels instead of adding duplicates.
    # DictReader/DictWriter (lesson 24) work with column NAMES, so the new photo_file column
    # simply stays empty ("") for older rows: restval = the value for a missing column.
    other_rows = []
    if LABELS_FILE.exists():
        with open(LABELS_FILE, newline="", encoding="utf-8") as f:
            other_rows = [row for row in csv.DictReader(f) if not is_this_photo(row)]

    # Write the whole file again ("w" = write from scratch): header, other photos, this photo.
    with open(LABELS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LABELS_HEADER, restval="")
        writer.writeheader()
        writer.writerows(other_rows)
        writer.writerows(rows)

    log.info("Saved %d labels for %s (%d corrected)", len(rows), photo_name, corrections)
    message = (f"Saved {len(rows)} plants for \"{original_name}\" ({corrections} corrected). "
               f"You now have {count_saved_labels()} labelled plants in total. "
               f"Upload the next photo above, or change answers below and save again "
               f"(that replaces this photo's labels).")
    # Stay on the same photo, with your answers selected, instead of an empty page.
    return result_page(photo_path, original_name, chosen=chosen, message=message)


# Lesson 13: the "Retrain model" button sends a form here.
@app.route("/retrain", methods=["POST"])
def retrain():
    # `global` lets this function REPLACE the `model` variable defined at the top of the file.
    # Without it, `model = ...` would only create a new local variable inside this function.
    global model

    try:
        new_model, report = train_my_model.train_from_labels(LABELS_FILE, MY_MODEL_PATH)
    except ValueError as problem:                        # not enough labels yet → explain why
        return render_template("index.html", error=str(problem))

    model = new_model                                    # from now on, every upload uses the new model

    # Lesson 14: keep it as a numbered version, so you can go back if it turns out worse
    number = model_versions.save_version(VERSIONS_DIR, new_model, report)
    model_versions.set_active(VERSIONS_DIR, number)
    beats = report["new"]["accuracy"] > report["baseline"]["accuracy"]
    log.info("Retrained version %d on %d plants: accuracy %.0f%% vs baseline %.0f%%", number,
             report["n_plants"], report["new"]["accuracy"] * 100, report["baseline"]["accuracy"] * 100)

    def line(name, s):
        return (f"{name}: weeds caught {s['weeds_caught']}/{report['n_weeds']}, "
                f"crops OK {s['crops_ok']}/{report['n_crops']}, accuracy {s['accuracy']:.0%}")

    return render_template(
        "index.html",
        message=(f"Retrained on {report['n_plants']} plants from {report['n_photos']} photos. "
                 f"Saved as version {number}, which is now in use. "
                 + ("It beats the baseline." if beats else
                    "Careful: it does NOT beat the baseline. Label more photos with weeds, or switch "
                    "to a better version in the Model versions table, if there is one.")),
        retrain_lines=[
            line("New model (checked on photos it didn't learn from)", report["new"]),
            line("Answers the model gave when you saved", report["old"]),
            line(f"Baseline ({report['baseline_name']})", report["baseline"]),
        ],
    )


# Lesson 14: switch to an earlier (or later) saved version.
@app.route("/use_version", methods=["POST"])
def use_version():
    global model
    try:
        number = int(request.form.get("version", ""))           # text from the form → whole number
        chosen = model_versions.load_version(VERSIONS_DIR, number)
    except ValueError:                                         # not a number, or no such version
        return render_template("index.html", error="That model version doesn't exist.")

    model = chosen                                             # use it from now on
    log.info("Switched to model version %d", number)
    joblib.dump(chosen, MY_MODEL_PATH)                         # ...and after a restart too
    model_versions.set_active(VERSIONS_DIR, number)
    return render_template("index.html", message=f"Now using model version {number}.")


# Lesson 16: a page that shows your labels per photo. A plain link (GET), because it only
# READS data and changes nothing. Retrain and Save use POST because they DO change files.
@app.route("/labels")
def labels(message=None):
    try:
        photo_rows = train_my_model.photo_report(LABELS_FILE)
    except ValueError as problem:
        return render_template("index.html", error=str(problem), message=message)

    # One hint: does a single photo hold most of your weeds (or crops)? Then the model can't
    # learn that label from the other photos, and it fails when that photo is held out.
    hints = []
    for label in ("weeds", "crops"):
        total = sum(row[label] for row in photo_rows)
        top = max(photo_rows, key=lambda row: row[label])
        if total and top[label] / total > 0.5:
            hints.append(f"{top[label]} of your {total} {label} come from one photo "
                         f"(\"{top['photo']}\"). Label more photos with {label} in them.")

    return render_template("index.html", photo_rows=photo_rows, hints=hints, message=message)


# Lesson 31: remove all saved labels of ONE photo (e.g. a thumbnail, lesson 30).
# POST + confirm, like Delete (lesson 27). Before changing anything, the whole labels file is
# copied to backups/, so a mistake can always be undone by copying it back.
@app.route("/remove_labels", methods=["POST"])
def remove_labels():
    key = request.form.get("key", "")
    if not LABELS_FILE.exists():
        return labels()
    with open(LABELS_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    keep = [row for row in rows if train_my_model.photo_key(row) != key]
    removed = len(rows) - len(keep)
    if removed == 0:                                  # allow-list: the key must be one of our photos
        return labels(message="No labels found for that photo, so nothing was removed.")

    # 1. Safety copy first: copy2 copies the file AND its date
    LABEL_BACKUP_DIR.mkdir(exist_ok=True)
    # The random part matters: two removals in the same second once got the SAME name, and the
    # second copy overwrote the first (found in lesson 31). Same fix as the photo names (lesson 23).
    copy_path = LABEL_BACKUP_DIR / f"my_labels-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}.csv"
    shutil.copy2(LABELS_FILE, copy_path)

    # 2. Write the file again without that photo's rows (the same pattern as lessons 11, 24, 27)
    with open(LABELS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LABELS_HEADER, restval="")
        writer.writeheader()
        writer.writerows(keep)

    log.info("Removed %d labels of %s; copy of the old file: %s", removed, key, copy_path.name)
    return labels(message=f"Removed {removed} labels of \"{key}\". The model hasn't changed yet: "
                          f"click Retrain to train without them. To undo, copy "
                          f"backups\\{copy_path.name} back to detector\\data\\my_labels.csv.")


# Lesson 23: the list of all uploaded photos, newest first.
@app.route("/history")
def history(message=None, error=None):
    rows = list(reversed(read_history()))
    for row in rows:
        row["result_image"] = f"uploads/{Path(row['photo_name']).stem}_result.png"
    return render_template("history.html", rows=rows, message=message, error=error)


# Lesson 27: delete one photo. POST only: a plain link (GET) can be opened by accident,
# e.g. by a browser loading pages ahead, and a link must never delete anything.
@app.route("/delete", methods=["POST"])
def delete_photo():
    photo_name = request.form.get("photo_name", "")
    row = find_in_history(photo_name)                  # allow-list: only photos we stored
    if row is None:
        return history(error="Photo not found, so nothing was deleted.")

    # 1. The two files. missing_ok=True: no error if one is already gone.
    (UPLOAD_DIR / photo_name).unlink(missing_ok=True)
    (UPLOAD_DIR / f"{Path(photo_name).stem}_result.png").unlink(missing_ok=True)

    # 2. Its line in history.csv
    photo_store.remove_from_history(HISTORY_FILE, photo_name)

    log.info("Deleted photo %s (%r)", photo_name, row["original_name"])
    # 3. my_labels.csv is NOT touched: labels hold the plants' measurements, not the photo
    return history(message=f"Deleted \"{row['original_name']}\" ({row['uploaded_at']}). "
                           f"Its saved labels were kept.")


# Lesson 23: open an old photo again. <photo_name> in the address is a VARIABLE part:
# /photo/20261222-093015-a3f9.jpg calls open_photo(photo_name="20261222-093015-a3f9.jpg").
@app.route("/photo/<photo_name>")
def open_photo(photo_name):
    row = find_in_history(photo_name)                 # allow-list: only photos we stored
    if row is None or not (UPLOAD_DIR / photo_name).exists():
        return render_template("index.html", error="Photo not found.")
    # Detected again with the model in use NOW, so the counts can differ from the history
    return result_page(UPLOAD_DIR / photo_name, row["original_name"])


# --- Lesson 37: label squares (for wheat) ------------------------------------------
def read_square_labels():
    """All saved square labels as a list of dictionaries (empty list if nothing saved yet)."""
    if not SQUARE_LABELS_FILE.exists():
        return []
    with open(SQUARE_LABELS_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def square_page(photo_name, original_name, message=None):
    """The labelling page: the photo with a clickable square over every square that has plants."""
    rgb = weed_detector.load_photo(UPLOAD_DIR / photo_name)
    height, width = rgb.shape[0], rgb.shape[1]
    saved = [r for r in read_square_labels() if r["photo_file"] == photo_name]
    saved_weeds = {(int(r["top"]), int(r["left"])) for r in saved if r["my_label"] == "weed"}

    cells = []
    for number, square in enumerate(squares.describe_squares(rgb)):
        top, left, bottom, right = square["box"]
        cells.append({
            "number": number,
            # positions in % of the photo, so the squares stay in place at any picture size
            "top": 100 * top / height, "left": 100 * left / width,
            "height": 100 * (bottom - top) / height, "width": 100 * (right - left) / width,
            "weed": (top, left) in saved_weeds,
        })
    return render_template("squares.html", photo_name=photo_name, original_name=original_name,
                           image=f"uploads/{photo_name}", cells=cells, n_saved_here=len(saved),
                           n_weeds_here=len(saved_weeds), message=message)


@app.route("/squares/<photo_name>")
def label_squares(photo_name):
    row = find_in_history(photo_name)                 # allow-list, as in /photo
    if row is None or not (UPLOAD_DIR / photo_name).exists():
        return render_template("index.html", error="Photo not found.")
    return square_page(photo_name, row["original_name"])


@app.route("/save_squares", methods=["POST"])
def save_squares():
    photo_name = request.form.get("photo_name", "")
    row = find_in_history(photo_name)
    if row is None or not (UPLOAD_DIR / photo_name).exists():
        return render_template("index.html", error="Photo not found.")

    # Measure the squares again, the same way as for the page, so number N is the same square.
    # A ticked box "weed_N" = weed; every other square with plants = wheat.
    rgb = weed_detector.load_photo(UPLOAD_DIR / photo_name)
    new_rows = []
    for number, square in enumerate(squares.describe_squares(rgb)):
        label = "weed" if f"weed_{number}" in request.form else "wheat"
        new_rows.append([photo_name, row["original_name"], *square["box"],
                         *square["features"], label])

    # Same pattern as /save (lesson 12): keep other photos' rows, replace this photo's rows
    keep = [r for r in read_square_labels() if r["photo_file"] != photo_name]
    SQUARE_LABELS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SQUARE_LABELS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SQUARE_LABELS_HEADER, restval="")
        writer.writeheader()
        writer.writerows(keep)
        csv.writer(f).writerows(new_rows)

    n_weeds = sum(1 for r in new_rows if r[-1] == "weed")
    log.info("Saved %d square labels for %s (%d weed)", len(new_rows), photo_name, n_weeds)
    return square_page(photo_name, row["original_name"],
                       message=f"Saved {len(new_rows)} squares: {n_weeds} weed, "
                               f"{len(new_rows) - n_weeds} wheat.")


# --- Lesson 39: the square model page (counts, Retrain, fair test per photo) -------
@app.route("/square_model")
def square_model(report=None, error=None):
    counts = train_squares.count_per_photo(SQUARE_LABELS_FILE) if SQUARE_LABELS_FILE.exists() else []
    # stored name → your file name; a deleted photo keeps its stored name
    names = {row["photo_name"]: row["original_name"] for row in read_history()}
    results = {r["photo"]: r for r in report["per_photo"]} if report else {}
    rows = [dict(count, name=names.get(count["photo"], count["photo"]),
                 result=results.get(count["photo"])) for count in counts]
    return render_template("square_model.html", rows=rows, report=report, error=error,
                           model_exists=SQUARE_MODEL_PATH.exists())


@app.route("/retrain_squares", methods=["POST"])
def retrain_squares():
    if not SQUARE_LABELS_FILE.exists():
        return square_model(error="No squares saved yet. Use Label squares on My photos first.")
    try:
        model, report = train_squares.train_squares(SQUARE_LABELS_FILE, SQUARE_MODEL_PATH)
    except ValueError as problem:               # too few photos or weed squares: say why
        return square_model(error=str(problem))
    new = report["new"]
    log.info("Retrained square model on %d squares, %d photos: %d/%d weeds caught, %d false alarms",
             report["squares"], report["photos"], new["weeds_caught"], new["weeds"], new["false_alarms"])
    return square_model(report=report)


# --- Lesson 40: use the square model: red squares where it sees weeds (wheat) ------
@app.route("/wheat/<photo_name>")
def wheat_weeds(photo_name):
    row = find_in_history(photo_name)                 # allow-list, as in /photo
    if row is None or not (UPLOAD_DIR / photo_name).exists():
        return render_template("index.html", error="Photo not found.")
    if not SQUARE_MODEL_PATH.exists():
        return square_model(error="No square model yet. Click Retrain squares first.")

    # Loaded on every visit (a ~1 MB file, quick), so a new Retrain squares is used right away
    model = joblib.load(SQUARE_MODEL_PATH)
    rgb = weed_detector.load_photo(UPLOAD_DIR / photo_name)
    height, width = rgb.shape[0], rgb.shape[1]
    cells = []
    for weed in squares.find_weed_squares(rgb, model):
        top, left, bottom, right = weed["box"]
        cells.append({"top": 100 * top / height, "left": 100 * left / width,     # % as in lesson 37
                      "height": 100 * (bottom - top) / height, "width": 100 * (right - left) / width,
                      "votes": round(100 * weed["weed_votes"])})
    log.info("Wheat check %s: %d weed squares", photo_name, len(cells))
    return render_template("wheat.html", photo_name=photo_name, original_name=row["original_name"],
                           image=f"uploads/{photo_name}", cells=cells)


if __name__ == "__main__":
    # debug=True: shows helpful errors and restarts when you save app.py.
    # Only for learning on your own computer. Never put a debug server on the internet.
    app.run(debug=True)
