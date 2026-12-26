# Lesson 24: Labels belong to the photo, not to its name

## The bug

Lesson 23 gave every upload a unique stored name, but `my_labels.csv` still matched labels by **your** file name. Phones often call every photo `image.jpg`, so:

1. Upload field A as `image.jpg`, label 2 plants, save → 2 rows for "image.jpg".
2. Upload field B, also `image.jpg`, label 3 plants, save → the app thinks it's the same photo and **replaces** A's 2 rows with B's 3.

Field A's labels are gone without a warning. Training had the same problem: it treated A and B as **one** photo.

## The fix: a key that's really unique

A **key** is the value used to say "these rows belong together". A good key must be **unique**: never shared by two different things. Your file name isn't unique, but the stored name from lesson 23 (`20261222-093015-a3f9.jpg`) is.

So `my_labels.csv` gets one more column, **`photo_file`**, holding the stored name:
```
photo,plant_number,...,model_label,my_label,photo_file
image.jpg,1,...,weed,crop,20261222-093015-a3f9.jpg   ← field A
image.jpg,1,...,weed,weed,20261222-094210-7c01.jpg   ← field B: same name, different key
```

## Old rows still work (backwards compatible)

Your 97 existing labels were saved before this column existed, so they have no `photo_file`. The rule:

```python
def photo_key(row):
    return row.get("photo_file") or row["photo"]   # the stored name if there is one, else your file name
```

- **Training** groups by `photo_key`: new rows by their unique photo, old rows by name, as before.
- **Saving** replaces the rows of *this* photo:
  - new rows if their `photo_file` matches
  - old rows if their **name** matches, so re-saving `sample2.jpg` still **replaces** its 66 old rows instead of doubling them
- The **labels per photo** page shows the upload time next to new-style names, e.g. `image.jpg (20261222-093015)`, so the two `image.jpg` photos can be told apart.

Nothing is converted in advance. The first time you save after this change, the file is rewritten with the new column (empty for the old rows).

## Two smaller ideas

**`csv.DictReader` / `csv.DictWriter`.** Before, `save()` worked with rows as plain lists, where "column 0" meant the photo. With a new column, counting positions gets fragile: one old test checked `row[-1]` ("the last column") for your label, and that's now `photo_file`! The dictionary versions use column **names**: `row["my_label"]`. `restval=""` fills a missing column with an empty string.

**Don't trust the browser, part 3.** Your file name used to come from a hidden field in the form, and the browser can send anything there. Now `save()` takes it from the app's own history (lesson 23).

## Checked

- 3 new tests, 31 in total, all passing:
  - two different photos with the same name keep their own labels
  - old rows without `photo_file` are still replaced by name
  - training sees same-named photos as two photos
- **The tests catch the bug:** on a copy of the app with the old match-by-name rule, 2 of them fail with `3 == 5` and `2 == 4`.
- **Your real labels** (checked on a copy): training reads the same 97 plants from 7 photos as before. Re-uploading and saving `sample2.jpg` replaced its 66 old rows with 66 new-style rows, so there are still 97 in total.

## Good to know

- The **lesson 12 notebook** still works with the new file. It ignores the extra column and matches by name, like before.
- Re-saving an **old** photo (labelled before lesson 24) by uploading it again works as before: it's matched by name. After that, its rows carry a `photo_file` and are matched by their unique name.
