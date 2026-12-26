# Lesson 31: Removing the labels of one photo, with a safety copy

## Why

Lesson 30 found that 4 of your labelled photos are thumbnails, about 148 pixels tall. Their plants were measured at a tiny size, so they may teach the model the wrong idea of "big" and "small". You might want to remove those labels, but until now the only way was editing `my_labels.csv` by hand, which is easy to get wrong.

Now **Check my labels per photo** has a **Remove labels** button on every row.

## Three safety rules

**1. Copy before you change.**
Before touching `my_labels.csv`, the app copies the whole file to `backups\my_labels-<date>-<time>.csv`. `shutil.copy2` copies the file and keeps its date. Every removal can be undone:
```
copy backups\my_labels-20261222-101500-a3f9.csv detector\data\my_labels.csv
```
(Stop the server first.) This is like lesson 28's backup, but automatic, right before a risky change.

**2. POST + "are you sure?"**
The same as Delete in lesson 27: a small form, a `confirm()` dialog, and a link (GET) is refused with 405.

**3. Only what exists.**
If no label row belongs to the photo sent by the browser, nothing is changed, and no copy is made either.

## What happens, step by step

1. You click **Remove labels** on a row → "Remove all 4 labels of this photo?" → OK.
2. The app reads all rows and keeps every row that belongs to a *different* photo. It uses the same `photo_key` as lesson 24: the stored name for new rows, your file name for old ones.
3. Safety copy, then the file is written again without that photo (the same pattern as lessons 11, 24, 27).
4. A green line says how many were removed, and where the copy is.
5. **The model doesn't change by itself:** click **Retrain** to train without those labels.

## Your labels right now

| Photo | Note |
|---|---|
| `sample2.jpg` | 66 labels; re-saved in lesson 26, so it now has a stored name (shown as `sample2.jpg (20261222-052634)`) |
| `sample crop.webp` | 2 labels; also re-saved in lesson 26 |
| `images (1).jpg`, `images (2).jpg`, `images.jpg`, `download.jpg` | **thumbnails, 148 pixels tall** (lesson 30) |
| `download (1).jpg` | 3 labels; I don't have this photo, so I can't tell its size |

### Should you remove the thumbnail labels?

That's your call. Here is the honest trade-off:
- **For:** their measurements come from a much smaller scale than the photos you'll use from now on (up to 1600 pixels). They mostly teach the model contradictions.
- **Against:** they're 26 of your 97 labels, and 12 of them are weeds from photos other than `sample2`. Your model needs exactly those (lesson 16).

My suggestion: **first label 3–5 new full-size photos with weeds.** Then remove the thumbnails, retrain, and compare the new version with the old one in the Model versions table (lesson 14). If it's worse, click **Use** on the old version: nothing is lost.

## What happened when we did it (2026-12-22)

Order: full backup zip → Retrain on all 97 (**v1**) → remove the 4 thumbnails (26 labels) → Retrain (**v2**).

| Version | Labels (photos) | Weeds caught | Crops OK | Accuracy | Baseline "always weed" |
|---|---|---|---|---|---|
| v1 | 97 (7) | 13 / 53 | 27 / 44 | 41% | 55% |
| v2 | 71 (3) | 5 / 41 | 27 / 30 | 45% | 58% |

Neither beats the baseline. The two scores **can't be compared directly**, because they were checked on different labels. v2 has only 3 photos, and 40 of its 41 weeds are in `sample2.jpg`: when that photo is held out, the model has 1 weed left to learn from. That is the real problem now, more than the thumbnails. v2 stays in use, because it learned only from photos at a size similar to what you'll upload from now on. **v1 is one click away** (Model versions → Use).

**A bug this found:** the 4 removals ran so fast that two happened in the same second. Both safety copies got the same name, `my_labels-20261222-054845.csv`, and the second overwrote the first. Nothing was lost: the copy of the complete 97-label file (`…054843.csv`) and the zip backup are intact. Now each copy name ends in 4 random characters, like the photo names in lesson 23, and a new test removes two photos right after each other and checks that there are 2 copies. **53 tests**, all passing.

## Files

| File | What changed |
|---|---|
| `web/app.py` | `/remove_labels` (POST), `LABEL_BACKUP_DIR`; the labels page can show a message |
| `detector/train_my_model.py` | each `photo_report` row also has its `key` |
| `templates/index.html` | a Remove labels button per row on the labels page |
| `tests/` | the safety copies go to the temporary folder too, plus 4 new tests. 52 in total, all passing. |

The 4 new tests check that:
- only that photo's labels are removed, and the copy is identical to the file before
- unknown photos are refused, with no change and no copy
- a link can't remove anything
- the page has one button per photo
