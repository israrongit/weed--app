# Lesson 23: Photo history

## The problem

Every upload used to be saved as `photo.jpg` (or `.png` / `.webp`) and its result as `result.png`, so each new photo **overwrote** the last one. Now every photo is kept, and a **My photos** page lists them all.

## Four ideas

**1. Unique file names.** Each upload is saved under a new name made of the date, the time and 4 random characters:
```
20261222-093015-a3f9.jpg          ← the photo
20261222-093015-a3f9_result.png   ← its picture with boxes
```
The date and time sort the names nicely. The random part (`secrets.token_hex(2)`) makes two uploads in the same second still differ.

Why not just use your own file name? Two different photos can both be called `image.jpg` (phones love that name), and a file name could even contain something like `../app.py`. **Never trust a name that came from the browser as a file path.**

**2. A history file.** `web/static/uploads/history.csv` gets one row per upload:
```
photo_name,original_name,uploaded_at,weeds,crops,unsure
20261222-093015-a3f9.jpg,field.jpg,2026-12-22 09:30,4,2,1
```
It's opened with `"a"` (append = add at the end), because rows are only ever added. Compare `my_labels.csv`, which is rewritten with `"w"`, because saving a photo again *replaces* its rows (lesson 11).

**3. A variable part in the address.** `@app.route("/photo/<photo_name>")`: the `<photo_name>` part can be anything, and Flask hands it to the function. So `/photo/20261222-093015-a3f9.jpg` calls `open_photo(photo_name="20261222-093015-a3f9.jpg")`.

**4. An allow-list.** The browser could send *any* name to `/photo/...` or `/save`. The app accepts a name **only if it's in history.csv**: a list of names the app made itself. Before, the rule was "the name must be `photo.<type>`"; now it's "the name must be one we stored".

## What was added

| Where | What |
|---|---|
| `app.py`, `home()` | saves each upload under a unique name, then `add_to_history()` |
| `app.py` | `read_history()`, `find_in_history()` (the allow-list) |
| `app.py`, `result_page()` | draws `<name>_result.png` and can return the counts for the history |
| `app.py`, `save()` | checks the photo name against the history |
| `app.py` | new pages: `/history` (the list) and `/photo/<photo_name>` (open an old photo) |
| `templates/history.html` | the list: preview, date, your file name, counts, an **Open** link |
| `index.html` | a **My photos** link next to "Check my labels per photo" |
| `tests/` | the history file goes to the temporary folder too, plus 4 new tests: 28 in total, all passing |

## Try it

1. Set your password first if you haven't yet (lesson 22), then start the app and log in.
2. Upload 2–3 photos.
3. Click **My photos**: newest first, each with a small preview and its counts.
4. Click **Open** on an older one. It's checked again with the model in use *now*, and you can correct and save its labels, just like after uploading.

## Good to know

- **Counts on the list are from the moment of upload.** If you retrain later, "Open" may show different counts: that's the new model at work.
- **The old files** `photo.jpg`, `photo.webp` and `result.png` were removed in lesson 27.
- **The folder grows** with every upload, about 0.1–1 MB per photo. Lesson 27 added a **Delete** button on My photos.
- ~~**Labels are matched by your file name** (lesson 11). If two *different* photos are both called `image.jpg`, saving labels for one replaces the labels of the other.~~ **Fixed in lesson 24:** labels are now matched by the unique stored name.
