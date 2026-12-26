# Lesson 16: Label balance, or why the model struggles

## The question

After the last Retrain, your model scored **47%**. Always saying "weed" scored **55%**. Is the model bad, or are the labels the problem? To find out, look at your labels **per photo**.

## Two ideas

**1. Balance.** A model learns a label from examples. If almost all your weed examples come from *one* photo, the model learns what weeds look like *in that photo* (that light, that camera, that soil), not what weeds look like in general.

**2. Leave one photo out.** To see how the model does on each photo fairly:
- for photo A: train on all the other photos, then label photo A
- for photo B: train on all the other photos, then label photo B
- ...and so on for every photo

Each photo gets labelled by a model that has never seen it, just like a new photo you upload. scikit-learn calls this `LeaveOneGroupOut`, where the "groups" are photos (as in lesson 10).

## What was added

| Where | What |
|---|---|
| `detector/train_my_model.py` | `photo_report(labels_file)`: per photo, the crop and weed counts plus how many plants were right with that photo held out |
| `web/app.py` | the `/labels` route, plus a hint when more than half of a label comes from one photo |
| `templates/index.html` | a "Check my labels per photo" link and the table (yellow = half or fewer right) |
| `tests/test_web.py` | 3 new tests: 20 in total, all passing |

**Why a link and not a button?** A link sends a **GET** request: "just show me something". Save and Retrain are **POST** forms because they *change* files. The rule: **GET reads, POST changes.** That's also why it's safe for the browser to reload or bookmark `/labels`.

## Your real labels (97 plants, 7 photos)

| Photo | Crops | Weeds | Right when held out |
|---|---|---|---|
| sample2.jpg | 26 | **40** | 26 / 66 (39%) |
| images (1).jpg | 7 | 5 | 9 / 12 (75%) |
| images (2).jpg | 4 | 4 | 4 / 8 (50%) |
| images.jpg | 2 | 2 | 2 / 4 (50%) |
| download (1).jpg | 2 | 1 | 2 / 3 (67%) |
| download.jpg | 1 | 1 | 1 / 2 (50%) |
| sample crop.webp | 2 | 0 | 2 / 2 (100%) |

The page also shows these hints:
> 40 of your 53 weeds come from one photo ("sample2.jpg"). Label more photos with weeds in them.
> 26 of your 44 crops come from one photo ("sample2.jpg"). Label more photos with crops in them.

**What this means:**
- **sample2.jpg is two thirds of everything.** When it's held out, the model has only 13 weeds left to learn from, so it gets just 39% of sample2 right.
- The other photos are tiny (2–12 plants), so their percentages jump around a lot. 1 out of 2 is "50%", but that's really just 2 plants.
- The model isn't broken. **It hasn't seen enough different photos with weeds yet.**

(The numbers differ slightly from the Retrain score, which uses up to 5 groups of photos instead of one photo at a time. The idea is the same.)

## What to do next

1. Upload **new top-down photos that contain several weeds**, ideally 5–10 different photos with 5+ weeds each.
2. Correct and save each one.
3. Open "Check my labels per photo" again. The hints should disappear once no single photo holds most of the weeds.
4. Click **Retrain** and compare the new version with the baseline in the Model versions table.

## Try it

The server is already running, so just reload http://127.0.0.1:5000 and click **Check my labels per photo**.
