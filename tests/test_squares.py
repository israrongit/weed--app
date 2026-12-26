"""Tests for lesson 36: cutting a photo into squares (detector/squares.py)."""

import numpy as np

import squares

SOIL = (0.47, 0.37, 0.27)
GREEN = (0.2, 0.63, 0.16)


def soil_photo(height, width):
    """A brown photo, as decimals 0..1 like load_photo gives."""
    rgb = np.zeros((height, width, 3))
    rgb[:] = SOIL
    return rgb


def test_squares_cover_the_photo_exactly():
    # 250 x 300 with size 100 → 3 rows x 3 columns; the bottom row is only 50 px tall
    boxes = squares.cut_into_squares(250, 300, 100)
    assert len(boxes) == 9
    assert boxes[-1] == (200, 200, 250, 300)
    # no gaps and no overlaps: the areas add up to the whole photo
    assert sum((b - t) * (r - l) for t, l, b, r in boxes) == 250 * 300


def test_bare_soil_squares_are_skipped():
    rgb = soil_photo(200, 200)
    rgb[20:80, 20:80] = GREEN                 # plant only in the top-left square
    found = squares.describe_squares(rgb, size=100)
    assert [s["box"] for s in found] == [(0, 0, 100, 100)]
    assert len(found[0]["features"]) == len(squares.SQUARE_FEATURE_NAMES)


def test_broad_leaf_is_wide_and_thin_leaves_are_not():
    rgb = soil_photo(200, 400)
    rows, cols = np.ogrid[:200, :400]
    rgb[(rows - 100) ** 2 + (cols - 100) ** 2 < 60 ** 2] = GREEN    # left: one round broad leaf
    for left in range(210, 400, 30):
        rgb[10:190, left:left + 8] = GREEN                          # right: thin 8 px "wheat" leaves
    broad, thin = squares.describe_squares(rgb, size=200)
    wide_share = squares.SQUARE_FEATURE_NAMES.index("wide share")
    assert broad["features"][wide_share] > 0.8
    assert thin["features"][wide_share] < 0.1


def test_find_weed_squares_marks_the_broad_leaf_only(tmp_path):
    # lesson 40: a model trained on made-up labels (weed = high wide share), then a real check
    import train_squares
    from test_train_squares import write_labels
    labels = write_labels(tmp_path / "squares.csv", ["a.jpg", "b.jpg"])
    model, report = train_squares.train_squares(labels, tmp_path / "model.joblib")

    rgb = soil_photo(200, 400)
    rows, cols = np.ogrid[:200, :400]
    rgb[(rows - 100) ** 2 + (cols - 100) ** 2 < 60 ** 2] = GREEN    # left: broad leaf
    for left in range(210, 400, 30):
        rgb[10:190, left:left + 8] = GREEN                          # right: thin leaves
    weeds = squares.find_weed_squares(rgb, model, size=200)
    assert [w["box"] for w in weeds] == [(0, 0, 200, 200)]
