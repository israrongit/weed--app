"""Tests for web/static/labelling.js (lesson 25).

The JavaScript normally runs in the browser. Node.js can run JavaScript without a browser,
so we ask Node to call findPlant() and print the answers as JSON, then check them in Python.
If Node.js isn't installed, these tests are skipped (not failed).
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

import app as web_app

JS_FILE = Path(__file__).parent.parent / "web" / "static" / "labelling.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


def find_plant(x, y, boxes):
    """Run findPlant(x, y, boxes) in Node.js and return its answer."""
    script = (f"const {{ findPlant }} = require({json.dumps(str(JS_FILE))});"
              f"console.log(JSON.stringify(findPlant({x}, {y}, {json.dumps(boxes)})));")
    output = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    return json.loads(output)


BOXES = [{"number": 1, "top": 0, "left": 0, "bottom": 100, "right": 100},    # big box
         {"number": 2, "top": 40, "left": 40, "bottom": 60, "right": 60},    # small box inside it
         {"number": 3, "top": 0, "left": 200, "bottom": 50, "right": 250}]   # somewhere else


def test_click_inside_a_box_finds_that_plant():
    assert find_plant(220, 10, BOXES) == 3


def test_overlapping_boxes_the_smallest_wins():
    assert find_plant(50, 50, BOXES) == 2          # inside both 1 and 2 → the small one
    assert find_plant(10, 10, BOXES) == 1          # only inside the big one


def test_click_outside_every_box_finds_nothing():
    assert find_plant(150, 150, BOXES) is None


def test_result_page_gives_javascript_what_it_needs(client, photo):
    from test_web import upload
    page = upload(client, photo)

    assert 'id="result-picture"' in page
    assert 'data-all="crop"' in page and 'data-all="weed"' in page
    assert len([b for b in page.split('data-box="')[1:]]) == 2        # one box per plant
    assert client.get("/static/labelling.js").status_code == 200       # the script can be loaded
