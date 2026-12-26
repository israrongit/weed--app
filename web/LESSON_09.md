# Lesson 9: Showing confidence in the web app

In lesson 8 we found that the random forest's **confidence** (the share of trees that agree) is
very useful:

| Confidence | Test plants | Correct |
|---|---|---|
| **≥ 80%** (sure) | 126 | **93%** |
| **< 80%** (unsure) | 60 | **68%** |

So the app should **tell the user** when it's unsure, instead of pretending every answer is
equally reliable. That's this lesson.

### What changes on the page
- **Green box** = sure crop, **red box** = sure weed (as before)
- **Yellow box** = **unsure**: *"please check this plant yourself"*
- Every box gets a **label** with the answer and confidence: `weed 97%`, or `crop? 71%` when unsure
- The result line counts the unsure plants: *"11 weeds, 2 crops, 6 unsure"*

Three small changes make this happen, one in each layer of the app.

---

## Change 1: `detect()` also returns the confidence

**File:** `detector/weed_detector.py`

Before, `detect()` asked the model for an answer with `predict`. Now it asks for the **votes**
with `predict_proba` (lesson 8) and picks the biggest share itself:

```python
votes = model.predict_proba([features])[0]    # e.g. [0.03, 0.97] = [crop, weed]
best = np.argmax(votes)                       # position of the biggest share → 1
label = model.classes_[best]                  # → "weed"
confidence = votes[best]                      # → 0.97
```

- `np.argmax` gives the **position** of the biggest number in a list. In `[0.03, 0.97]` that's
  position `1`.
- `model.classes_` is the list of class names in the same order, `["crop", "weed"]`, so position
  `1` is `"weed"`.

The answer is **exactly the same** as `predict` gives (we checked on photo 003, for both the tree
and the forest). We just also keep the confidence. Each plant is now:

```python
{"box": (top, left, bottom, right), "label": "weed", "confidence": 0.97, "area": 3367}
```

### Concept: adding to a "contract" without breaking it
Code that only reads `"box"` and `"label"` (like lesson 6's notebook) keeps working, because it
simply ignores the new `"confidence"` key. **Adding** information is safe. **Renaming** or
**removing** a key would break every place that uses it.

---

## Change 2: the server decides colours and draws labels

**File:** `web/app.py`

### The threshold
```python
SURE = 0.8    # below this confidence, a plant is shown as "unsure" (yellow)
```
Same 80% as in lesson 8. It lives in the **app**, not in the detector, because *how to show*
uncertainty is a decision for the app. The detector just reports the facts.

### A tiny helper function
```python
def is_sure(plant):
    return plant["confidence"] >= SURE
```
It's used in several places, so we write the rule **once**. If you change `SURE`, everything
follows.

### Drawing (Pillow)
For each plant, `draw_boxes` now:
1. picks the colour: **yellow** if not sure, otherwise **green** (crop) or **red** (weed)
2. draws the box
3. writes the label just **above** the box:
   - `f"{p['confidence']:.0%}"` turns `0.97` into `"97%"` (`:.0%` = "as a percentage, 0 decimals")
   - a `?` is added after the label when unsure
   - `stroke_width=2, stroke_fill=(0, 0, 0)` gives the letters a **black outline**, so they're
     readable on both soil and leaves
   - the text size grows with the photo (`picture.width // 60`), so it's readable on big and
     small photos

### The counts
Weeds and crops now only count **sure** plants. Unsure plants get their own count:
```python
n_weeds=sum(is_sure(p) and p["label"] == "weed" for p in plants),
n_unsure=sum(not is_sure(p) for p in plants),
```
(`True` counts as 1 and `False` as 0, so `sum(...)` counts how many are `True`.)

---

## Change 3: the page explains the colours

**File:** `web/templates/index.html`

The result line shows `{{ n_unsure }}`, and a short legend explains green, red and yellow. The
threshold is passed in as `sure_percent`, so the page always shows the **real** value of `SURE`.

---

## Run it

Same as lesson 7, from the `weed-app` folder:
```
.venv\Scripts\python.exe web\app.py
```
Open **http://127.0.0.1:5000**. Stop with **Ctrl + C**.

## What you should see

| Upload | Result line | What to notice |
|---|---|---|
| `detector/data/cwfid/images/003_image.png` | **11 weeds, 2 crops, 6 unsure** | Broad-leaved weeds are red at 98–100%. The big feathery carrot at the top is **yellow, "crop? 76%"**: right answer, but the model isn't sure. |
| `detector/data/cwfid/images/030_image.png` | **2 weeds, 1 crops, 4 unsure** | More than half the plants are unsure. The model is honest about a hard photo. |
| `detector/images/sample2.jpg` | **60 weeds, 0 crops, 6 unsure** | Still nearly everything "weed". Confidence can't fix a model that has never seen this crop (lesson 6). A model can be **confidently wrong** on photos unlike its training data. |

The last row is important: **confidence is only meaningful on photos like the training photos.**

## Try it

Change `SURE = 0.8` in `app.py` to `0.95` and save. With `debug=True`, the server restarts by
itself. Upload photo 003 again: **more** plants turn yellow. Then try `0.6`: **fewer** turn
yellow, but more of the green and red answers will be wrong.

That's the trade-off: a **high** threshold means *fewer mistakes you trust, but more plants to
check by hand*. A **low** threshold means *less checking, but more hidden mistakes*.

## Recap

| Idea | Meaning |
|---|---|
| **`predict_proba` + `argmax`** | the answer **and** how sure the model is |
| **Adding a key is safe** | old code ignores new keys; renaming or removing breaks things |
| **Threshold in the app** | the detector reports facts; the app decides how to show them |
| **Helper function** | write a rule once (`is_sure`), use it everywhere |
| **Yellow = unsure** | honest uncertainty: the user checks the hard cases |
| **Confidently wrong** | on unfamiliar photos, high confidence means nothing |
