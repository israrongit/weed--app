# Lesson 13: Retrain the model from the web page

### Why this lesson
After lesson 12, improving the model meant **leaving the app**:

```
correct + save in the app → open the lesson 12 notebook → run it → stop the server → start it again
```

That's five steps, and it's easy to forget the restart (the server keeps using the **old** model
until it restarts). In this lesson the whole loop happens **inside the app**:

```
correct + save → click "Retrain model" → the new model is used right away
```

### What changes on the page
- Near the top: a **"Retrain model on my 97 labels"** button (the number is your saved labels).
- After clicking it, a message and three lines comparing the **new model**, the **answers the model gave
  when you saved**, and the **baseline**, the same honest check as lesson 12.
- If there aren't enough labels yet, a red message explains what's missing.

Three pieces make it work.

---

## Piece 1: Training as a reusable function

**New file:** `detector/train_my_model.py`

In lesson 6 we moved **detection** out of notebooks into `weed_detector.py`, so the web app could use
it. Now we do the same for **training**: lesson 12's steps become one function:

```python
model, report = train_my_model.train_from_labels(LABELS_FILE, MY_MODEL_PATH)
```

| Function | What it does | From lesson |
|---|---|---|
| `read_labels(file)` | read the CSV, last row per plant wins → `X`, `y`, old answers, photos | 12 |
| `score(true, predicted)` | weeds caught, crops OK, accuracy | 4, 5 |
| `train_from_labels(file, path)` | check there are enough labels → grouped cross-validation → train on everything → save → report | 10, 12 |

`report` is a dictionary, e.g. `report["new"]["accuracy"]`, so the app can show the numbers however
it likes. The function doesn't print anything itself.

### Concept: raising an error with a friendly message
When there aren't enough labels, the function **raises** an error instead of training a useless model:

```python
raise ValueError(f"Not enough labels yet: you have {n_photos} photos, ...")
```

`raise` stops the function immediately and sends the problem **up** to whoever called it. The caller
decides what to do with it. The notebook would show it as an error, and the web app turns it into a red message.

---

## Piece 2: The `/retrain` route

**File:** `web/app.py`

```python
@app.route("/retrain", methods=["POST"])
def retrain():
    global model
    try:
        new_model, report = train_my_model.train_from_labels(LABELS_FILE, MY_MODEL_PATH)
    except ValueError as problem:
        return render_template("index.html", error=str(problem), ...)
    model = new_model
    ...
```

### Concept: `try` / `except`
```python
try:
    ...something that might fail...
except ValueError as problem:
    ...what to do if it fails...
```
If `train_from_labels` raises a `ValueError`, Python jumps to the `except` part, and `problem`
holds the error. `str(problem)` is its message, which we show on the page. Without `try`, the error
would crash the request and show Flask's red debug page.

### Concept: `global`
`model` is created at the **top** of `app.py`, outside any function. Every upload uses it.

Inside a function, `model = new_model` would normally create a **new local** variable that disappears
when the function ends, so the app would keep using the old model. `global model` says: *"I mean the
`model` at the top of the file"*. Now the assignment **replaces** it, and the next upload uses the
new model, with no restart needed.

(The new model is also **saved** to `my_forest.joblib`, so it's still there after a restart.)

---

## Piece 3: The button and the results

**File:** `web/templates/index.html`

```html
<form method="post" action="{{ url_for('retrain') }}">
  <button type="submit">Retrain model on my {{ n_saved }} labels</button>
</form>
```

It's a form with **no inputs**, just a button. Clicking it sends a POST to `/retrain`. Everything the
server needs is already in `my_labels.csv`.

The results come back as a list, `retrain_lines`, which the page shows with a Jinja loop as bullet points.

---

## Run it

```
.venv\Scripts\python.exe web\app.py
```
Open **http://127.0.0.1:5000**. Stop with **Ctrl + C**.

## What you should see

1. Near the top: **"Retrain model on my 97 labels"**.
2. Click it. After a few seconds:
   > Retrained on 97 plants from 7 photos. The new model is now in use. Upload a photo to try it.
   > - New model (checked on photos it didn't learn from): weeds caught 15/53, crops OK 31/44, accuracy 47%
   > - Answers the model gave when you saved: weeds caught 53/53, crops OK 0/44, accuracy 55%
   > - Baseline (always weed): weeds caught 53/53, crops OK 0/44, accuracy 55%

   These are the same numbers as the lesson 12 notebook, because it's the same steps and the same data.
3. Now use the loop: upload a **new** photo → correct the table → **Save my labels** → **Retrain** →
   watch whether "weeds caught" goes up.

## Things to know

- **Retraining always replaces the model**, even if the new one is worse. Read the three lines
  before you rely on it. If the new model doesn't beat the baseline, label more photos (especially
  ones with weeds).
- **"Answers the model gave when you saved"** mixes answers from different models: older labels were saved
  while the CWFID model was in use, newer ones with your own model.
- **Retraining takes a few seconds** and the page waits for it. With thousands of labels it would take
  longer, and real apps then train in the background. For us, waiting is fine.

## Recap

| Idea | Meaning |
|---|---|
| **Training as a function** | `train_from_labels()` = lesson 12 in one call, usable from the app |
| **`raise ValueError(...)`** | stop and report a problem to the caller |
| **`try` / `except`** | catch the problem and turn it into a friendly message |
| **`global model`** | let a function replace the app-wide model, so no restart is needed |
| **Form with only a button** | a POST request that needs no input data |
| **The full loop** | upload → correct → save → retrain, all in the browser |
