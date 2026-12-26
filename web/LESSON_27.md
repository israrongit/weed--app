# Lesson 27: Deleting photos, safely

## Why

Every upload is kept since lesson 23, so the folder only grows. Now **My photos** has a **Delete** button on each row.

## What Delete removes, and what it keeps

| Removed | Kept |
|---|---|
| the photo (`20261222-093015-a3f9.jpg`) | **your saved labels** in `my_labels.csv` |
| its result picture (`..._result.png`) | every other photo |
| its line in `history.csv` | |

Why keep the labels? Each label row stores the plant's **8 measurements** (lesson 3), not the picture. Training only needs those numbers, so your labelling work isn't lost. You just can't **Open** that photo any more.

## Four safety ideas

**1. Deleting uses POST, never a link.**
A link (`<a href="/delete?...">`) is a GET request, and GET must never change anything (lesson 16). Browsers sometimes load links ahead of time, and link previews open them too, so a deleting link could fire without you clicking. So Delete is a small **form** with `method="post"`. A test checks that `GET /delete` is refused with **405** ("this page doesn't accept GET").

**2. Are you sure?**
```html
<form ... onsubmit="return confirm('Delete this photo and its result? Your saved labels stay.')">
```
`confirm()` is built into every browser: it shows **OK / Cancel**. `onsubmit="return ..."` means: if the answer is false (Cancel), don't send the form. That's one line of JavaScript (lesson 25), right in the HTML.

**3. The allow-list again** (lesson 23).
Only names found in `history.csv` can be deleted. A made-up name like `../app.py` or `keep_me.txt` is refused, and a test checks that such a file survives.

**4. Rewrite, don't edit in place.**
To remove one line from `history.csv`, the app reads every row, keeps all the others, and writes the file again with `"w"`. That's the same pattern as replacing labels in `my_labels.csv` (lesson 11).

`unlink(missing_ok=True)` deletes a file but doesn't crash if it's already gone, e.g. if you deleted it by hand.

## Clean-up of the old leftovers

The files from before lesson 23 were deleted, after checking they weren't needed:
- `photo.jpg`: an exact copy of `detector/images/download.jpg`
- `photo.webp`: an exact copy of `detector/images/sample crop.webp`
- `result.png`: just a drawing of boxes, made again whenever a photo is shown

## Files

| File | What changed |
|---|---|
| `web/app.py` | new `/delete` route (POST); `history()` can show a message |
| `templates/history.html` | a Delete button per row, with the confirm dialog, plus message lines |
| `tests/test_web.py` | 4 new tests: removes the right files and row, keeps labels, refuses unknown names, refuses GET. 39 in total, all passing. |

## Try it

Start the app, log in, open **My photos**, and click **Delete** on one photo. Click **Cancel** first: nothing happens. Then click Delete again and choose **OK**: the row disappears, and a green line says the labels were kept.

Note: you have two photos in the history right now (`sample2.jpg` and `sample crop.webp`, uploaded during lesson 26). Both are also in `detector/images/`, so deleting them from the app loses nothing.
