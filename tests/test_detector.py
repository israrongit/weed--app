"""Tests for detector/weed_detector.py (lessons 1-3, 6, 9, 10).

Every test follows the same pattern:
    arrange  → prepare the input
    act      → run the code being tested
    assert   → check the result. If an assert is False, the test FAILS and pytest shows why.
"""

import numpy as np

import weed_detector


class FakeModel:
    """A pretend model that always gives the same votes (a "test double").

    detect() only needs .classes_ and .predict_proba(), so this is enough, and the
    test doesn't depend on whatever the real model learned.
    """
    classes_ = np.array(["crop", "weed"])

    def __init__(self, weed_votes):
        self.weed_votes = weed_votes

    def predict_proba(self, rows):
        return np.array([[1 - self.weed_votes, self.weed_votes] for _ in rows])


def test_load_photo_gives_three_channels_from_0_to_1(photo):
    rgb = weed_detector.load_photo(photo)

    assert rgb.shape == (200, 300, 3)              # rows, columns, R G B
    assert 0.0 <= rgb.min() and rgb.max() <= 1.0   # decimals, not 0..255 (lesson 1's overflow trap)


def test_find_plants_finds_each_separate_plant(photo):
    plants = weed_detector.find_plants(weed_detector.load_photo(photo))

    assert len(plants) == 2                        # the photo has 2 green squares


def test_tiny_specks_are_ignored(tmp_path):
    from conftest import make_field_photo
    path = make_field_photo(tmp_path / "speck.png", [(50, 50, 40), (150, 250, 5)])   # 5x5 = 25 px

    plants = weed_detector.find_plants(weed_detector.load_photo(path))

    assert len(plants) == 1                        # the 25-pixel speck is below MIN_AREA (200)


def test_plant_features_are_8_numbers_and_a_square_is_solid(photo):
    rgb = weed_detector.load_photo(photo)
    first = weed_detector.find_plants(rgb)[0]

    features = weed_detector.plant_features(first, rgb)

    assert len(features) == len(weed_detector.FEATURE_NAMES) == 8
    solidity = features[weed_detector.FEATURE_NAMES.index("solidity")]
    assert solidity > 0.95                         # a filled square has no gaps (lesson 3)


def test_detect_returns_box_label_confidence_and_area(photo):
    plants = weed_detector.detect(photo, FakeModel(weed_votes=0.9))

    assert len(plants) == 2
    for p in plants:
        assert set(p) == {"box", "label", "confidence", "area"}   # the "contract" (lessons 6, 9)
        assert p["label"] == "weed"
        assert abs(p["confidence"] - 0.9) < 1e-9


def test_weed_threshold_gives_the_crop_the_benefit_of_the_doubt(photo):
    model = FakeModel(weed_votes=0.6)                       # 60% of the votes say weed

    majority = weed_detector.detect(photo, model, weed_threshold=0.5)
    careful = weed_detector.detect(photo, model, weed_threshold=0.65)   # lesson 10

    assert all(p["label"] == "weed" for p in majority)      # 60% > 50% → weed
    assert all(p["label"] == "crop" for p in careful)       # 60% is not > 65% → crop
    assert all(abs(p["confidence"] - 0.4) < 1e-9 for p in careful)   # 40% of votes say crop
