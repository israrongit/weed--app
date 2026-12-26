"""Weed detector: photo in → list of plants (box + crop/weed label) out.

This file collects the steps from lessons 1, 2, 3 and 5 into reusable functions,
so that notebooks (and later the web app) can simply `import weed_detector`.
"""

import numpy as np
import matplotlib.pyplot as plt
from skimage.filters import threshold_otsu
from skimage import morphology, measure

MIN_AREA = 200        # shapes smaller than this (pixels) are ignored, as in lesson 3
BRUSH_RADIUS = 2      # size of the cleaning brush, as in lesson 2

FEATURE_NAMES = ["area", "circularity", "elongation", "solidity",
                 "mean R", "mean G", "mean B", "mean ExG"]


def load_photo(path):
    """Load a photo as decimals 0..1 with exactly 3 channels (R, G, B). Lesson 1."""
    image = plt.imread(path)
    rgb = image[:, :, :3]                      # drop transparency if present
    if rgb.dtype == np.uint8:
        rgb = rgb.astype(np.float32) / 255.0   # JPG: 0..255 → 0..1
    return rgb


def find_plants(rgb):
    """Find separate plant shapes in a photo. Lessons 1 and 2.

    Returns a list of shapes (scikit-image "regions"), each at least MIN_AREA pixels.
    """
    exg = 2 * rgb[:, :, 1] - rgb[:, :, 0] - rgb[:, :, 2]   # Excess Green
    mask = exg > threshold_otsu(exg)                       # plant vs soil

    brush = morphology.disk(BRUSH_RADIUS)
    clean = morphology.closing(morphology.opening(mask, brush), brush)

    labels_img = measure.label(clean, connectivity=2)
    return [p for p in measure.regionprops(labels_img) if p.area >= MIN_AREA]


def plant_features(plant, rgb):
    """The 8 numbers that describe one plant: 4 shape + 4 colour. Lessons 3 and 5."""
    rows, cols = plant.coords[:, 0], plant.coords[:, 1]    # every pixel of this plant
    mean_r, mean_g, mean_b = rgb[rows, cols].mean(axis=0)
    return [
        plant.area,
        4 * np.pi * plant.area / plant.perimeter ** 2,     # circularity
        plant.eccentricity,                                # elongation
        plant.solidity,
        mean_r, mean_g, mean_b,
        2 * mean_g - mean_r - mean_b,                      # mean ExG (same as averaging ExG)
    ]


def detect(path, model, weed_threshold=0.5):
    """Photo in → list of plants out. This is the one function the web app will call.

    Each plant is a small dictionary:
        {"box": (top, left, bottom, right), "label": "crop" or "weed",
         "confidence": 0 to 1, "area": pixels}
    "confidence" is the share of votes for the chosen label (lesson 8), e.g. 0.97 = very sure.

    weed_threshold (lesson 10): a plant is called "weed" only if MORE than this share of the
    votes says weed. 0.5 = simple majority. Higher = more careful with the crop.
    """
    weed_column = list(model.classes_).index("weed")      # which vote column belongs to "weed"
    rgb = load_photo(path)
    results = []
    for plant in find_plants(rgb):
        features = plant_features(plant, rgb)
        weed_votes = model.predict_proba([features])[0][weed_column]   # e.g. 0.97
        label = "weed" if weed_votes > weed_threshold else "crop"
        confidence = weed_votes if label == "weed" else 1 - weed_votes
        results.append({
            "box": plant.bbox,
            "label": label,
            "confidence": float(confidence),               # share of votes for that label
            "area": int(plant.area),
        })
    return results
