# Lesson 33: Tidying a big file, with the tests as a safety net

## The problem

`app.py` grew a little in almost every lesson: **564 lines, 37 functions**, about a third of the project's code. Finding things gets slow, and changes get risky.

Real projects split big files into **modules**: smaller files, each with **one job**.

## What moved where

| File | Its one job | Lines |
|---|---|---|
| `web/drawing.py` (**new**) | draw the coloured, numbered boxes | 44 |
| `web/photo_store.py` (**new**) | get an upload ready (turn upright, shrink); read and write `history.csv` | 85 |
| `web/app.py` | the routes: what happens for each page and button | 564 → **478** |

`app.py` uses them like any module: `import drawing`, then `drawing.draw_boxes(...)`.

## The rule: app.py decides WHERE, modules decide HOW

Every function in the new modules gets the files it works on as **arguments**:
```python
photo_store.read_history(HISTORY_FILE)          # app.py says which file
photo_store.prepare_photo(photo_path, MAX_SIDE, SMALL_SIDE)
drawing.draw_boxes(photo_path, plants, result_path, SURE)
```
The modules never decide *where* files are. Two small helpers in `app.py`, `read_history()` and `find_in_history()`, fill in `HISTORY_FILE`, so the routes stay short.

### Why this rule matters: the trap, shown for real

The tests send `app.py` to temporary folders (lesson 15: `monkeypatch.setattr(web_app, "HISTORY_FILE", ...)`). That only changes **app.py's** setting. If `photo_store.py` had its **own** fixed path to `history.csv`, the tests couldn't redirect it.

I tried exactly that on a **scratch copy** of the project: one line in `photo_store.py` used its own path instead of the argument. Result:
- **15 tests failed**, so the problem was noticed...
- ...but by then the tests had already written **24 rows into the copy's "real" `history.csv`**.

In your real project, those would have been 24 fake photos in your history. **Passing paths in as arguments makes that impossible.**

## Refactoring = changing the shape, not the behaviour

Moving code around without changing what it does is called **refactoring**. How do you know nothing changed? Lesson 15's tests:

1. **Before:** I took a fingerprint (md5 checksum) of all 20 of your real data files: labels, models, uploads, password hash, backups and log.
2. Moved the code.
3. **After:** all **53 tests pass**, without changing any test, and all 20 fingerprints are **identical**.

Without the tests, I'd have had to click through every page by hand, and still might have missed something.

## When to split a file

- It's hard to find things in it.
- A group of functions belongs together and doesn't need the rest (here: drawing; photo files).
- You'd like to test a part on its own.

Not just because a file is "long": 478 lines with clear sections is fine. The remaining code in `app.py` is the routes, and they belong together.

## New words

| Word | Meaning |
|---|---|
| **module** | a `.py` file you can `import` |
| **refactoring** | changing how code is organised, without changing what it does |
| **argument** (parameter) | a value handed to a function, e.g. `history_file` |
| **global setting** | a value at the top of a file (`HISTORY_FILE = ...`) that functions use directly |
| **safety net** | tests that tell you when a change broke something |
