# Weed Detector

A small web app that finds the plants in a top-down field photo and marks each one as **crop** or **weed**. You can correct its answers and retrain it on your own labels, right in the browser.

For **wheat**, where the plants touch and can't be found one by one, there is a second mode that judges the photo in **squares** instead (lessons 36–40, see *Wheat mode* below).

It was built from scratch, one lesson at a time, as a learning project. Every file has comments, and each lesson has its own notebook or guide (see the list at the end).

## What it does

1. You upload a photo, or several at once (they then appear in My photos, to label one by one). Phone photos are turned upright and shrunk to at most 1600 pixels; small photos get a warning.
2. The app finds every plant and draws a numbered box on each one:
   - **green** = crop
   - **red** = weed
   - **yellow** = unsure
3. You correct the wrong answers and click **Save my labels**. Click a box in the picture to flip crop ↔ weed, or use **All crop** / **All weed**.
4. **Retrain** teaches the model from all your labels. Every retrained model is kept as a numbered version, so you can switch back if a new one is worse.
5. **Check my labels per photo** shows where your labels come from, and which photos the model still gets wrong. **Remove labels** drops one photo's labels (a safety copy goes to `backups/` first).
6. **My photos** lists every upload with its counts. Open one to check it again or label it later, or Delete it (your labels stay).

## How it works, from photo to answer

```
photo
  │  load_photo()      pixels as R, G, B numbers from 0 to 1
  ▼
ExG = 2G − R − B       "how green" each pixel is                       (lesson 1)
  │  Otsu threshold    green enough → plant, otherwise soil            (lesson 1)
  ▼
mask
  │  find_plants()     clean the mask, split it into separate plants,
  │                    drop specks smaller than 200 pixels             (lesson 2)
  ▼
plants
  │  plant_features()  8 numbers per plant: area, circularity, elongation,
  │                    solidity, mean R, mean G, mean B, mean ExG      (lessons 3, 5)
  ▼
random forest          100 decision trees vote crop or weed            (lesson 8)
  │  weed only if more than half of the votes say weed                 (lesson 10)
  ▼
detect()  →  [{box, label, confidence, area}, ...]                     (lessons 6, 9)
  │
  ▼
web app                draws the boxes; yellow when fewer than 80% of
                       the votes agree                                 (lessons 7, 9)
```

And the learning loop:

```
your corrections ──Save──▶ detector/data/my_labels.csv ──Retrain──▶ new model version ──▶ used for the next photo
                                                                    (models/versions/)
```

## Wheat mode (lessons 36–40)

In wheat, the long leaves touch and cross, so `find_plants()` turns the whole field into one giant "plant" (on one test photo the biggest one held 87% of all the green). Wheat mode doesn't look for plants:

```
photo
  │  cut_into_squares()   a grid of 100 × 100 pixel squares; squares under 5% green are skipped
  ▼
squares
  │  square_features()    7 numbers per square: green share, WIDE SHARE, mean R, G, B,
  │                       mean ExG, edges
  │                       wide share = how much of the green survives an "opening" with a
  │                       disk of radius 18: thin wheat leaves vanish, broad weed leaves stay
  ▼
square forest           100 trees, class_weight="balanced" (weeds are rare), vote weed / wheat
  ▼
red squares on the photo
```

The loop in the app: **My photos** → **Label squares** (click every square with a weed, then Save squares) → **Square model (wheat)** → **Retrain squares** (a fair test that holds each photo out, plus a score per photo) → **Wheat weeds** shows the model's red squares on any photo.

## Project layout

| Path | What it is |
|---|---|
| `detector/weed_detector.py` | the detector: `load_photo`, `find_plants`, `plant_features`, `detect` |
| `detector/train_my_model.py` | training on your labels: `train_from_labels`, `photo_report` |
| `detector/model_versions.py` | saving, listing and switching model versions |
| `detector/squares.py` | wheat mode: cut a photo into squares, 7 numbers per square, `find_weed_squares` |
| `detector/train_squares.py` | wheat mode: train and fairly test the square forest |
| `detector/NN_*.ipynb` | the lesson notebooks: each one explains and tests one idea |
| `detector/images/` | sample photos |
| `detector/data/my_labels.csv` | **your labels**: the most valuable file in the project |
| `detector/data/my_square_labels.csv` | **your square labels** for wheat (weed / wheat per square) |
| `web/app.py` | the Flask web app (pages: `/`, `/save`, `/retrain`, `/use_version`, `/labels`, `/login`, `/logout`, `/history`, `/photo/<name>`, `/delete`, `/remove_labels`; wheat mode: `/squares/<name>`, `/save_squares`, `/square_model`, `/retrain_squares`, `/wheat/<name>`) |
| `web/drawing.py` | draws the coloured, numbered boxes (lesson 33) |
| `web/photo_store.py` | prepares uploads and keeps `history.csv` (lesson 33) |
| `web/serve.py` | runs the app with waitress, also reachable from your phone |
| `web/set_password.py` | sets the app's password (stores only its hash) |
| `web/templates/index.html` | the page |
| `web/templates/squares.html`, `square_model.html`, `wheat.html` | the wheat-mode pages (label squares, train, show red squares) |
| `web/static/labelling.js` | the JavaScript for faster labelling (runs in the browser) |
| `web/LESSON_NN.md` | the lesson guides for the web app |
| `tests/` | automated tests (pytest) |
| `LESSON_17.md` | the git lesson |
| `requirements.txt` | the exact packages and versions |
| `backup.py` | zips everything except what can be rebuilt, into `backups/` |
| `logs/app.log` | the app's diary when run with `serve.py`: every action and every error. Send its last lines when reporting a problem. |
| `CLAUDE.md` | working rules and detailed notes for every lesson |

## Run it

Run these from the `weed-app` folder, on Windows.

| What | Command |
|---|---|
| Web app (debug server, for building) | `.venv\Scripts\python.exe web\app.py` → http://127.0.0.1:5000 |
| Web app (real server) | `.venv\Scripts\python.exe web\serve.py` → http://127.0.0.1:8080 |
| On your phone, same home Wi-Fi | `.venv\Scripts\python.exe web\serve.py lan` → it prints the address |
| Tests | `.venv\Scripts\python.exe -m pytest` |
| Backup (then copy the zip off the computer!) | `.venv\Scripts\python.exe backup.py` → `backups\weed-app-<date>.zip` |

Stop a server with Ctrl + C.

**Password (lesson 22):** before the first start, set one with `.venv\Scripts\python.exe web\set_password.py` (run it again to change it). Only its hash is stored, in `web/password_hash.txt`. It is still plain `http://` with one shared password, so use `lan` on your home Wi-Fi only.

## Set it up again from scratch

git doesn't save the virtual environment, the dataset or the trained models (see `.gitignore`). To rebuild them:

1. **Python packages:** with Python 3.12, run
   ```
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt --retries 10 --timeout 120
   ```
2. **CWFID dataset** (only needed for notebooks 05–10 and 19): download it from https://github.com/cwfid/dataset and unzip it into `detector/data/cwfid/` (the folders `images/`, `annotations/`, `masks/` and `train_test_split.yaml`). Its licence allows **non-commercial research only**.
3. **Models:**
   - `models/weed_tree.joblib`: run notebook 06
   - `models/weed_forest.joblib`: run notebook 08 (both need CWFID)
   - `models/my_forest.joblib` (**used by the web app**): run notebook 12. It trains on your `my_labels.csv`, so no dataset is needed.
   - `models/square_forest.joblib` (wheat mode): click **Retrain squares** in the app, or run notebook 38. It trains on `my_square_labels.csv`.

## How good is it?

| Model | Checked on | Accuracy | Notes |
|---|---|---|---|
| Random forest on CWFID (`weed_forest`) | 186 test plants, 21 photos | **85%** | carrot fields only; the threshold of 0.65 keeps 81% of crops safe |
| Your model (`my_forest`, version 2) | 71 labels, 3 photos (thumbnails removed, lesson 31) | **45%** (baseline 58%) | 40 of the 41 weeds come from one photo. Since then the non-wheat labels were removed (302 wheat plant labels left), not retrained |
| Wheat squares (`square_forest`) | 461 squares, 3 wheat photos, each held out in turn (lesson 38) | 85% (baseline 86%) | **weeds caught 18 / 65**, false alarms 23 / 396; "always wheat" catches 0. Wide share is the most useful number |

**What would help most:**
- **For wheat: many more photos with Label squares**, each with several weeds, including small and feathery ones. With 3 photos the square model catches about 1 weed in 4 on a photo it hasn't seen; the Square model page shows the score after every Retrain squares.
- **At least 16 labelled photos.** On CWFID, 1–3 photos are pure luck (38–83%), 4 beat the baseline, and 16 is where crops start being recognised (lesson 32).
- **Full-size photos, taken the same way.** 4 of the 7 labelled photos are thumbnails (148 px tall), where most plants are too small to find and areas aren't comparable (lesson 30).
- **More labelled photos with weeds in them.** About 5–10 different top-down photos with several weeds each, so that no single photo holds most of the weeds (lesson 16).
- **Better splitting of plants that touch.** Two touching plants become one blob with one label. Two methods (watershed, and erode → label → grow back) were tried without a proven gain, because overlapping leaves leave no thin bridge to cut.

**Things that were tested and rejected:**
- extra features (patchiness, extent, edges): no gain beyond chance (lesson 19)
- watershed splitting: per-pixel accuracy fell from 84.5% to 81–84%
- erode → label → grow back splitting: no proven gain; erosion size 3 might help crops a little (lesson 21)
- a per-pixel classifier (colour + neighbourhood): 80.7% of plant pixels vs 84.3% for blobs, crop pixels 38% vs 51% (lesson 34)

## The lessons

| # | Topic | Where |
|---|---|---|
| 1 | Excess Green + Otsu: separate plants from soil | `detector/01_exg_segmentation.ipynb` |
| 2 | Clean the mask, find and measure each plant | `detector/02_plant_blobs.ipynb` |
| 3 | Shape features: circularity, elongation, solidity | `detector/03_shape_features.ipynb` |
| 4 | Hand labels and a one-feature rule; the baseline trap | `detector/04_labels_and_rules.ipynb` |
| 5 | Decision tree on CWFID; train/test; overfitting | `detector/05_machine_learning.ipynb` |
| 6 | A reusable detector module; saving models | `detector/06_reusable_detector.ipynb` |
| 7 | Flask web app: upload and boxes | `web/LESSON_07.md` |
| 8 | Random forest; votes as confidence; feature importance | `detector/08_random_forest.ipynb` |
| 9 | Confidence on the page: yellow = unsure | `web/LESSON_09.md` |
| 10 | Costs of mistakes; weed threshold; grouped cross-validation | `detector/10_weed_threshold.ipynb` |
| 11 | Correction table: save your labels | `web/LESSON_11.md` |
| 12 | Train on your own labels | `detector/12_train_on_my_labels.ipynb` |
| 13 | Retrain button | `web/LESSON_13.md` |
| 14 | Model versions and switching back | `web/LESSON_14.md` |
| 15 | Automated tests with pytest | `web/LESSON_15.md` |
| 16 | Labels per photo: balance and leave-one-photo-out | `web/LESSON_16.md` |
| 17 | Version control with git | `LESSON_17.md` |
| 18 | A real server (waitress) and your phone | `web/LESSON_18.md` |
| 19 | Do new features help? The luck band | `detector/19_new_features.ipynb` |
| 20 | Wrap-up: this README and `requirements.txt` | `README.md` |
| 21 | Splitting plants that touch: erode → label → grow back | `detector/21_split_touching_plants.ipynb` |
| 22 | A password: hashing, sessions, cookies, secret key | `web/LESSON_22.md` |
| 23 | Photo history: unique names, history.csv, an allow-list | `web/LESSON_23.md` |
| 24 | Labels belong to the photo: a unique key, backwards compatible | `web/LESSON_24.md` |
| 25 | Faster labelling: click-to-flip and All buttons (JavaScript) | `web/LESSON_25.md` |
| 26 | Hands-on run-through: use everything, step by step | `LESSON_26.md` |
| 27 | Deleting photos safely: POST, confirm, allow-list | `web/LESSON_27.md` |
| 28 | Backup and restore: a dated, checked zip | `LESSON_28.md` |
| 29 | Logging and a friendly error page | `web/LESSON_29.md` |
| 30 | Photo size matters: shrink, turn upright, warn | `web/LESSON_30.md` |
| 31 | Removing one photo's labels, with a safety copy | `web/LESSON_31.md` |
| 32 | How many labelled photos do I need? A learning curve | `detector/32_how_many_photos.ipynb` |
| 33 | Tidying a big file into modules, with tests as a safety net | `web/LESSON_33.md` |
| 34 | A pixel classifier instead of blobs | `detector/34_pixel_classifier.ipynb` |
| 35 | Uploading several photos at once | `web/LESSON_35.md` |
| 36 | Wheat: squares instead of plants | `detector/36_wheat_squares.ipynb` |
| 37 | Labelling squares in the web app | `web/templates/squares.html` |
| 38 | Training on squares: rare weeds, class weights | `detector/38_train_on_squares.ipynb` |
| 39 | Square model page: Retrain squares + score per photo | `web/templates/square_model.html` |
| 40 | Wheat weeds: red squares from the square model | `web/templates/wheat.html` |
| 41 | Wrap-up: wheat mode in the README, requirements, backup | `README.md` |

## Credits and licence

- Training data for the CWFID model: *Crop/Weed Field Image Dataset* (Haug & Ostermann, 2014), https://github.com/cwfid/dataset. **Non-commercial research use only.** Models trained on it (`weed_tree`, `weed_forest`) inherit that limit.
- Built with numpy, matplotlib, scikit-image, Pillow, scikit-learn, joblib, Flask, waitress and pytest.
- **Code:** MIT licence, see `LICENSE`.
- **Photos** in `detector/images/`: used under the owner's own licence. They are **not** covered by the MIT licence; don't reuse them without permission.
