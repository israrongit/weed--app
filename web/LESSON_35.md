# Lesson 35: Uploading several photos at once

## Why

Lesson 32 showed the model needs about **16 labelled photos**. Uploading them one by one means 16 rounds of "choose file → Find weeds → label → back". Now you can choose **all of them at once**, then label them one by one from **My photos**.

## How to use it

1. Click the file button, then select several photos: **Ctrl + click** to pick single ones, **Shift + click** for a whole range, or **Ctrl + A** for all photos in the folder. On a phone, most browsers let you tick several photos.
2. Click **Find weeds**. Each photo is checked in turn: about 0.2–1.5 seconds per photo.
3. You land on **My photos**: "Uploaded 5 photos. Open each one below to check and label it."
4. Click **Open** on each one, correct it (click-to-flip, lesson 25), **Save**, then go back to My photos for the next one.

Choosing a **single** photo works exactly as before: its result shows right away.

## What's new in the code

**1. `multiple`** on the file input lets the browser send several files in one form.

**2. `request.files.getlist("photo")`** gives all of them as a list. Before, `request.files.get("photo")` gave only the first. An empty form still sends one nameless "file", so the app drops files without a name.

**3. One bad file doesn't stop the rest.** A `.txt` chosen by mistake is **skipped** and named in a red line, and the other photos are still processed. That's kinder than refusing the whole batch.

**4. Splitting a long function into helpers (lesson 33's idea again).** The upload code is now three small helpers, so one photo and many photos share exactly the same steps:

| Helper | Its job |
|---|---|
| `store_upload()` | save under a unique name (lesson 23), turn upright and shrink if needed (lesson 30) |
| `analyse_photo()` | detect the plants, draw the boxes, count them |
| `record_upload()` | add the row to `history.csv` (lesson 23) and a line to the diary (lesson 29) |

`result_page()` now uses `analyse_photo()` too, so nothing is written twice.

## Tested

3 new tests, 56 in total, all passing:
- three photos at once: all stored, analysed (a result picture each) and listed, in the right order
- a `.txt` among photos is skipped with a message; the 2 photos still go in
- a single photo still shows its result page directly

I also fingerprinted all of your real data files: unchanged.

## Your next labelling session, step by step

1. Take 5–10 **top-down, full-size** photos, from the same height, with **several weeds** each (lessons 16, 30, 32).
2. Upload them all at once.
3. Open → **All crop** or **All weed**, whichever is more common → click the few that differ → **Save**. Repeat for each photo.
4. **Check my labels per photo**: is one photo still holding most of the weeds?
5. **Retrain**, and compare in **Model versions**.
6. `.venv\Scripts\python.exe backup.py`, then copy the zip off the computer (lesson 28).
