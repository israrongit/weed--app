# Lesson 30: Photo size matters

## What I found

The sizes of the photos you labelled:

| Photo | Size (pixels) |
|---|---|
| `download.jpg`, `images.jpg`, `images (1).jpg`, `images (2).jpg` | only **148 pixels tall** (they look like web thumbnails) |
| `sample crop.webp` | 474 × 316 |
| `sample2.jpg` | 720 × 1600 |
| CWFID (the dataset the first model learned from) | 1296 × 966 |
| a typical phone photo | about 4000 × 3000 |

## The experiment: one photo, four sizes

CWFID photo 003, shrunk and enlarged:

| Size | Plants found | Typical plant area | Time |
|---|---|---|---|
| 194 × 144 (thumbnail) | **2** | 292 px | 0.04 s |
| 648 × 483 | 15 | 1,071 px | 0.07 s |
| 1296 × 966 (original) | 19 | 2,094 px | 0.20 s |
| 3888 × 2898 (phone) | 27 | 8,449 px | **1.50 s** |

**Three lessons:**
1. **Tiny photos lose plants.** A plant must be at least 200 pixels (`MIN_AREA`, lesson 2). In a thumbnail most plants are smaller, so only 2 of 19 are found. The others are never seen, and never labelled.
2. **"Area" depends on the photo size.** Double the width and height, and every plant has **4 times** the pixels. The model learns rules like "area above 3000 → crop" (lessons 5, 8). Those rules mean something different at every photo size. Mixing thumbnails and big photos teaches the model contradictions.
3. **Big photos are slow.** A phone photo takes about 7 times longer, and gets cut into more pieces.

## The fix, at upload: `prepare_photo()`

| Step | Why |
|---|---|
| **Turn upright** (`ImageOps.exif_transpose`) | Phones often store a photo sideways, plus a small **EXIF** tag: "turn me 90°". Viewers obey the tag, but our code reads raw pixels, so the boxes would land on a sideways picture. Now the pixels are turned for real. |
| **Shrink big photos** to at most 1600 pixels on the longest side (`thumbnail`) | Close to the CWFID size: fast, and plant sizes stay in a similar range. `thumbnail` keeps the shape (4000 × 3000 → 1600 × 1200) and never enlarges. |
| **Warn about small photos** (longest side under 600) | "Small photo (266×148 pixels): many plants are too few pixels to be found…" |

**Why not enlarge small photos?** Enlarging adds no detail: a blurry plant just becomes a bigger blurry plant.

**Your labels are safe:** photos of 1600 pixels or less are never changed, and all your labelled photos are 1600 pixels or less. A photo is only written again if it had to be turned or shrunk.

### A trap I hit while building this

`exif_transpose` returns a **copy** even when nothing needs turning. My first check ("did I get the same picture back?") was therefore always "no", so *every* photo would have been saved again, slightly recompressed each time. I read Pillow's source to find this. Now the code checks the EXIF tag itself (`0x0112`; 1 = "already upright"), and a test checks that a normal photo stays **byte for byte** the same file.

## Tested

4 new tests, 48 in total, all passing:
- a 4000 × 3000 photo becomes 1600 × 1200
- a sideways phone photo (EXIF tag 6) becomes upright
- a normal photo is byte-for-byte unchanged
- a small photo gets the warning

## What this means for your labels

Four of your seven labelled photos are thumbnails, 148 pixels tall. Their plants were measured at a tiny size, unlike the others. This is another reason, besides having few weeds (lesson 16), why the model struggles.

**Advice:** label **full-size** photos from now on, ideally all taken the same way (same height above the ground, straight down). If you still have the full-size originals of the thumbnails, upload those and label them again. Then the thumbnail labels can be removed. If you want to do that, I'll help: changing your labels file is your decision.
