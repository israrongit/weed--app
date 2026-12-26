# Lesson 11: Correct the model and save your own labels

### Why this lesson
Our model only knows **CWFID carrots**. On your own photo (`sample2.jpg`) it calls almost everything
"weed" (lesson 6). No setting can fix that. The model needs **labelled examples from your own fields**.

The best person to give those labels is **you**, and the easiest moment is **right after the app
shows its answers**: you look at the boxes, fix the wrong ones, and save. This loop is called
**human in the loop**:

```
 photo → model guesses → you correct the mistakes → saved as labels → (lesson 12) train a better model
```

### What changes on the page
1. Every box gets a **number**: `#3 weed 97%`
2. Under the picture there's a **table**, with one row per numbered plant, the model's answer and
   **crop / weed** buttons. The model's answer is already selected. Unsure rows are yellow.
3. **Save my labels** adds every row to `detector/data/my_labels.csv`.
4. The page shows how many labelled plants you've saved so far.

---

## Concept 1: A second route

Until now the app had **one** route: `/`. Lesson 11 adds a second one:

```python
@app.route("/save", methods=["POST"])
def save():
    ...
```

The correction table is its **own form**, and it sends to that address:

```html
<form method="post" action="{{ url_for('save') }}">
```

`url_for('save')` asks Flask for the address of the function `save`, which is `/save`. If you ever
rename the address, the page still works.

Each route does **one job**: `/` shows and analyses photos, `/save` stores your labels.

---

## Concept 2: A form with many inputs

### Radio buttons
```html
<input type="radio" name="label_3" value="crop">
<input type="radio" name="label_3" value="weed" checked>
```
Radio buttons that share a **name** form a group: you can only pick **one**. `checked` pre-selects
it. We pre-select the model's answer, so you only touch the wrong ones.

Every plant gets its own name (`label_1`, `label_2`, …), made with a Jinja **loop**:
```html
{% for row in table %}
  ... name="label_{{ row.number }}" ...
{% endfor %}
```
In Python, `request.form.get("label_3")` gives `"crop"` or `"weed"`.

### Hidden inputs
```html
<input type="hidden" name="photo_name" value="photo.png">
<input type="hidden" name="model_3" value="weed">
```
**Hidden** inputs aren't shown on the page, but they're sent along with the form. We use them to
send back **which photo** this was and **what the model said** for each plant, so we can count
your corrections.

---

## Concept 3: The server forgets everything between requests

Each request is handled **on its own**. When you click *Save*, the server doesn't remember the photo
or the plants from the upload a minute ago. This is a basic property of the web (HTTP is
"**stateless**").

So `save()` simply **does the work again**:
```python
rgb = weed_detector.load_photo(photo_path)
plants = weed_detector.find_plants(rgb)
```
Same photo + same code → **same plants in the same order**, so `label_3` is still plant `#3`.
(Our test checked this: plant #1's saved area, 929 pixels, matches its box.)

---

## Concept 4: Saving to a CSV file

**CSV** (comma-separated values) is the simplest table file: one line per row, values separated
by commas. Excel can open it, and so can Python's `csv` module.

```
photo,plant_number,area,circularity,elongation,solidity,mean R,mean G,mean B,mean ExG,model_label,my_label
003_image.png,1,929.0,0.7619,0.7342,0.9235,0.1598,0.4238,0.1598,0.5281,weed,crop
```

We save the plant's **8 features** (not the photo itself), plus what the model said and what **you**
said. That's exactly the `X` and `y` that lesson 12 needs for training.

### Saving again replaces, never duplicates
If you save the **same photo** twice (for example to fix a mistake), its old rows must go, or those
plants would count twice. So `save()`:

1. **reads** the file and keeps the rows of all **other** photos
2. **writes the whole file again** with `"w"`: header, the other photos' rows, then this photo's new rows

```python
other_rows = [row for row in reader if row and row[0] != original_name]   # drop THIS photo's old rows
...
with open(LABELS_FILE, "w", newline="", encoding="utf-8") as f:          # "w" = write from scratch
    writer = csv.writer(f)
    writer.writerow(LABELS_HEADER)
    writer.writerows(other_rows)
    writer.writerows(rows)
```
- `"w"` = **write**: start the file from scratch. That's safe here because we put the old rows back.
  (`"a"` = append would only add to the end.)
- `with open(...) as f:` closes the file automatically when the block ends.

---

## Concept 5: Never trust what the browser sends

A form can be faked: anyone could send `photo_name=../app.py`. So `save()` checks the name before
using it:

```python
if (Path(photo_name).stem != "photo" or Path(photo_name).suffix not in ALLOWED
        or not photo_path.exists()):
    return render_template("index.html", error="Photo not found. Please upload it again.")
```
Only our own `photo.jpg` / `photo.png` / … files in the uploads folder are accepted.
Text you send back (like the original file name) is shown safely, because Jinja **escapes** it.

---

## Run it

```
.venv\Scripts\python.exe web\app.py
```
Open **http://127.0.0.1:5000**. Stop with **Ctrl + C**.

## What you should see

1. The page says *"You have saved **0** labelled plants of your own so far."*
2. Upload `detector/data/cwfid/images/003_image.png`. You get the picture with **numbered** boxes
   (#1 to #19) and a table with **19 rows**, **6 of them yellow**.
3. Compare a few boxes with the table, e.g. **#2 crop? 76%** is the big feathery carrot at the top.
4. Change one or two answers and click **Save my labels**. **The picture and table stay on screen**,
   with your answers selected, and a message like:
   **"Saved 19 plants for "003_image.png" (2 corrected). You now have 19 labelled plants in total."**
   Changed your mind? Change an answer and save again. That **replaces** this photo's labels.
5. Open `detector/data/my_labels.csv` in VS Code: a header line plus one line per plant.

### Now the real use: your own photo
Upload **`detector/images/sample2.jpg`**. The model will call almost everything "weed". Go through the
table and mark your **crop** plants as **crop**, then save. Those are the first labels a model has
ever had for **your** field.

## Limits to know about

- **Photos are told apart by their file name.** Saving again with the same name replaces the old
  labels (good for fixing mistakes). But two **different** photos with the **same** file name would
  replace each other, so give your photos different names.
- **Only the features are saved**, not the photo. If we change the features in `weed_detector.py`
  later, these rows won't match the new features any more.
- **Merged plants** (lesson 2) are still one row. Label them by what **most** of the shape is.
- **You need many labels.** CWFID gave us 351 training plants. A few photos' worth is a start, but a
  model trained on 20 plants won't be reliable.

## Recap

| Idea | Meaning |
|---|---|
| **Human in the loop** | the model guesses, a person corrects, the corrections become training data |
| **Second route** | `/save` has one job: store the labels |
| **`url_for('save')`** | asks Flask for a route's address |
| **Radio buttons** | same `name` = pick one; `checked` = pre-selected |
| **Hidden inputs** | data sent with the form but not shown |
| **Stateless** | the server forgets between requests, so `save()` finds the plants again |
| **CSV, read + rewrite** | keep the other photos' rows, write everything back with `"w"`; re-saving replaces |
| **Check inputs** | never trust what the browser sends |
