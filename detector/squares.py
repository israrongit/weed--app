"""Lesson 36: cut a photo into squares and describe each square with a few numbers.

Why squares? In wheat, the leaves touch and cross, so find_plants() sees the whole field
as one giant "plant". Instead of finding plants, we look at each square of the photo
and later ask "is there a weed in this square?".
"""

import numpy as np
from scipy import ndimage as ndi
from skimage.filters import threshold_otsu, sobel

SQUARE_SIZE = 100     # pixels per side; a 1200 x 1600 photo → 12 x 16 = 192 squares
MIN_GREEN = 0.05      # squares with less than 5% plant pixels are bare soil: skipped
WIDE_RADIUS = 18      # leaves narrower than ~36 px (wheat) vanish in the "wide" test; broad leaves stay

SQUARE_FEATURE_NAMES = ["green share", "wide share", "mean R", "mean G", "mean B",
                        "mean ExG", "edges"]


def plant_mask(rgb):
    """True where a pixel is plant, False where it is soil (Excess Green + Otsu, lesson 1)."""
    exg = 2 * rgb[:, :, 1] - rgb[:, :, 0] - rgb[:, :, 2]
    return exg > threshold_otsu(exg)


def wide_mask(mask, radius=WIDE_RADIUS):
    """Keep only plant parts that are WIDE: an opening with a disk (lesson 2's cleaning brush,
    but much bigger). A thin wheat leaf can't hold the disk, so it disappears; a broad weed
    leaf can, so it stays. Done once on the whole photo, so squares don't cut leaves in half.

    Lesson 37: morphology.opening with disk(18) took 5 s per photo. This does exactly the same
    (checked: 0 pixels differ) in 0.35 s, with "distance to the nearest pixel of the other kind":
      1. the disk's centre fits where the nearest soil pixel is MORE than `radius` away
      2. the disk then covers every pixel within `radius` of such a centre
    """
    centres = ndi.distance_transform_edt(mask) > radius
    return ndi.distance_transform_edt(~centres) <= radius


def cut_into_squares(height, width, size=SQUARE_SIZE):
    """Boxes (top, left, bottom, right) covering the whole photo, row by row.
    Squares at the right and bottom edges are smaller if the photo doesn't divide evenly.
    """
    boxes = []
    for top in range(0, height, size):
        for left in range(0, width, size):
            boxes.append((top, left, min(top + size, height), min(left + size, width)))
    return boxes


def square_features(rgb, mask, wide, edges, box):
    """The 7 numbers describing one square (same order as SQUARE_FEATURE_NAMES)."""
    top, left, bottom, right = box
    square_mask = mask[top:bottom, left:right]
    plant_pixels = rgb[top:bottom, left:right][square_mask]       # only the green pixels
    mean_r, mean_g, mean_b = plant_pixels.mean(axis=0)
    green = square_mask.sum()
    return [
        square_mask.mean(),                                       # share of the square that is plant
        wide[top:bottom, left:right].sum() / green,               # share of the plant that is wide leaf
        mean_r, mean_g, mean_b,
        2 * mean_g - mean_r - mean_b,                             # mean ExG of the plant pixels
        edges[top:bottom, left:right].mean(),                     # texture: many leaf edges = high
    ]


def find_weed_squares(rgb, model, threshold=0.5, size=SQUARE_SIZE):
    """Lesson 40: photo + trained square model → the squares the model calls weed.

    Returns [{"box": (top, left, bottom, right), "weed_votes": 0..1}], only squares whose
    share of weed votes is MORE than threshold (lesson 10's idea: higher = fewer false alarms,
    lower = fewer missed weeds).
    """
    found = describe_squares(rgb, size)
    if not found:
        return []
    weed_column = list(model.classes_).index("weed")
    votes = model.predict_proba([s["features"] for s in found])[:, weed_column]   # all squares at once
    return [{"box": s["box"], "weed_votes": float(v)}
            for s, v in zip(found, votes) if v > threshold]


def describe_squares(rgb, size=SQUARE_SIZE, min_green=MIN_GREEN):
    """Photo in → list of {"box": (top, left, bottom, right), "features": [7 numbers]}.
    Only squares with enough plant in them; bare soil squares are left out.
    """
    mask = plant_mask(rgb)
    wide = wide_mask(mask)
    edges = sobel(rgb.mean(axis=2))         # edge strength of the grey photo (lesson 19)
    squares = []
    for box in cut_into_squares(rgb.shape[0], rgb.shape[1], size):
        top, left, bottom, right = box
        if mask[top:bottom, left:right].mean() < min_green:
            continue
        squares.append({"box": box, "features": square_features(rgb, mask, wide, edges, box)})
    return squares
