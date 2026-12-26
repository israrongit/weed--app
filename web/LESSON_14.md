# Lesson 14: Model versions: keep every model, go back to a better one

### Why this lesson
Lesson 13's **Retrain** button always **replaces** the model, even when the new one is worse, and the
old model is gone. That happens more often than you'd think: one badly labelled photo, or a photo
from a different field, can make the next model worse.

Real machine learning projects never throw models away. They keep **versions**:

```
 v1  97 labels   accuracy 47%
 v2  85 labels   accuracy 48%   ← in use
 v3  ...
```

and can switch back to any of them. That's this lesson.

### What changes on the page
- Every click on **Retrain** saves the new model as the **next version** (v1, v2, v3, …) and uses it.
- A **"Model versions"** section (click it to open) lists every version, newest first, with its honest
  scores. Versions that **don't beat the baseline** are yellow.
- Every version that isn't in use has a **Use** button to switch to it.
- After retraining, the message says whether the new version **beats the baseline**, and warns if it doesn't.

---

## Piece 1: `detector/model_versions.py`

All versions live in one folder, `detector/models/versions/`:

| File | What it holds |
|---|---|
| `v1.joblib`, `v2.joblib`, … | one saved model per retrain |
| `versions.csv` | one line per version: when, how many labels, weeds caught, crops OK, accuracy, baseline |
| `active.txt` | the number of the version in use, so the app still knows after a restart |

| Function | What it does |
|---|---|
| `save_version(folder, model, report)` | next number = number of versions + 1, save `v<N>.joblib`, **append** a line to `versions.csv` |
| `list_versions(folder)` | read `versions.csv` → list of dictionaries (`[]` if none yet) |
| `load_version(folder, number)` | load `v<N>.joblib`, or raise `ValueError` if it doesn't exist |
| `get_active` / `set_active` | read and write `active.txt` |

### Concept: a log file you only append to
`versions.csv` is opened with `"a"` (append): new versions are added to the end, and **old lines are never
changed**. That makes it a **history**: you can always see what each version was trained on and how good
it was. (Compare with `my_labels.csv` in lesson 11, which is rewritten because labels can be corrected.)

### Concept: a timestamp
```python
time.strftime("%Y-%m-%d %H:%M")      # → "2026-12-22 10:30"
```
`strftime` ("string from time") turns the current time into text using a pattern: `%Y` = year,
`%m` = month, `%d` = day, `%H:%M` = hours:minutes.

---

## Piece 2: Two changes in `web/app.py`

### Retrain also saves a version
```python
number = model_versions.save_version(VERSIONS_DIR, new_model, report)
model_versions.set_active(VERSIONS_DIR, number)
beats = report["new"]["accuracy"] > report["baseline"]["accuracy"]
```
`my_forest.joblib` is still written too. It's always a **copy of the version in use**, so the app
starts with the right model.

### A new route: `/use_version`
```python
@app.route("/use_version", methods=["POST"])
def use_version():
    global model
    try:
        number = int(request.form.get("version", ""))
        chosen = model_versions.load_version(VERSIONS_DIR, number)
    except ValueError:
        return render_template("index.html", error="That model version doesn't exist.")
    model = chosen                           # use it now (global, as in lesson 13)
    joblib.dump(chosen, MY_MODEL_PATH)       # ...and after a restart
    model_versions.set_active(VERSIONS_DIR, number)
```
- `int("3")` turns the text `"3"` into the number `3`. `int("abc")` raises a `ValueError`, and so does
  `load_version` for a version that doesn't exist. **One** `except` catches both: never trust what the
  browser sends (lesson 11).

---

## Piece 3: A context processor (and a bug it fixes)

The versions table should be on **every** page. Passing `versions=...` to every `render_template(...)`
call is easy to forget. In fact we had already forgotten `n_saved` on the error pages: they showed
*"Retrain model on my  labels"* with no number.

Flask has a tool for this, the **context processor**:

```python
@app.context_processor
def values_for_every_page():
    ...
    return {"n_saved": count_saved_labels(), "versions": versions, "active_version": ...}
```
Flask runs this function **before every page** and adds what it returns to the template. Now no route
can forget them, and the `n_saved=count_saved_labels()` lines in the routes could be deleted.

## Piece 4: The table (Jinja)

New template tricks in `index.html`:

| Jinja | Meaning |
|---|---|
| `{{ versions\|length }}` | how many items are in the list |
| `{% for v in versions\|reverse %}` | loop newest first |
| `v.accuracy\|float` | text from the CSV → number, so we can calculate a percentage |
| `v.version\|int == active_version` | text → whole number, to compare with the active version |
| `<details><summary>…</summary> … </details>` | HTML: a section that opens when you click its title |

The `|` is a **filter**: it takes the value on the left and changes it.

---

## Run it

```
.venv\Scripts\python.exe web\app.py
```
Open **http://127.0.0.1:5000**.

## What you should see

1. No versions table yet: nothing has been retrained since versions existed.
2. Click **Retrain model on my 97 labels**. Message: *"…Saved as version 1, which is now in use.
   Careful: it does NOT beat the baseline…"* (47% vs 55% with your current labels).
3. Open **Model versions (1)**. One yellow row: **v1 · 97 (7) · 15 / 53 · 31 / 44 · 47% · 55% · in use**.
4. Label another photo (with weeds!), save, and **Retrain** again. Now there are two rows. Compare them.
   If v2 is worse, click **Use** on v1. Message: *"Now using model version 1."*

## Things to know

- **Scores of different versions aren't perfectly comparable.** Each version is checked on the labels
  that existed **when it was trained**. More labels usually means a harder, more honest check. Use the
  table as a guide, not an exact ranking.
- **Old versions are never deleted.** Each is a few hundred KB, which is fine for now.
- **The models from before lesson 14** (the third lesson 12 training) aren't in the table. Your first
  click on Retrain makes v1 from your current labels.

## Recap

| Idea | Meaning |
|---|---|
| **Model versions** | keep every trained model with its scores, never throw one away |
| **Rollback** | switch back to an earlier version with one click |
| **Append-only log** | `versions.csv` is history: new lines are added, old lines never change |
| **`time.strftime`** | current time as text |
| **`int(...)` + `except ValueError`** | turn form text into a number safely |
| **Context processor** | values added to every page automatically, so no route can forget them |
| **Jinja filters** | `\|length`, `\|reverse`, `\|float`, `\|int` |
