# Lesson 15: Automated tests with pytest

## The problem

Every time we changed the app, someone had to check it by hand: upload a photo, click Save, look at the CSV, click Retrain... That's slow, and it's easy to forget a step. That's how the "saving twice duplicates rows" bug slipped through in lesson 11.

**Automated tests** are small Python functions that do those checks for you. Run them all with one command and they report in about 2 seconds whether everything still works.

## What a test looks like

Every test has 3 parts: **arrange → act → assert**.

```python
def test_find_plants_finds_each_separate_plant(photo):
    rgb = weed_detector.load_photo(photo)        # arrange: prepare the input
    plants = weed_detector.find_plants(rgb)      # act: run the code being tested
    assert len(plants) == 2                      # assert: check the result
```

- `assert something` does nothing when `something` is True. When it is False, the test **fails**.
- pytest finds tests by their names: files called `test_*.py` and functions called `test_*`.
- A test's name says what should be true, so a failure reads like a sentence:
  `FAILED test_saving_the_same_photo_twice_replaces_instead_of_duplicating`.

## New ideas in this lesson

| Idea | What it means | Where |
|---|---|---|
| **fixture** | A helper that a test asks for by putting its name in the brackets: `def test_x(photo):`. pytest runs the fixture first and hands over the result. | `tests/conftest.py` |
| **`tmp_path`** | A built-in fixture: a brand-new empty folder for each test, deleted later. | everywhere |
| **`monkeypatch`** | Swaps a setting for one test and puts the real value back afterwards, even if the test fails. | the `client` fixture |
| **test client** | A pretend browser built into Flask: `client.post("/save", data=...)` sends the same thing the form sends. | `tests/test_web.py` |
| **fake photo** | A 200×300 picture of brown "soil" with green squares as "plants". We know the right answer (2 plants), so we can check it. | `make_field_photo` |
| **fake model** | A pretend model that always gives the same votes. It tests `detect()`'s threshold logic without depending on what the real model learned. | `FakeModel` |

## Your real files are safe

The `client` fixture points the app at temporary copies:

```python
monkeypatch.setattr(web_app, "LABELS_FILE", tmp_path / "my_labels.csv")
monkeypatch.setattr(web_app, "MY_MODEL_PATH", models / "my_forest.joblib")
monkeypatch.setattr(web_app, "VERSIONS_DIR", models / "versions")
monkeypatch.setattr(web_app, "UPLOAD_DIR", tmp_path / "uploads")
```

So the tests never change `my_labels.csv`, your models or your uploaded photos. I checked this: those files kept their old timestamps after the test run.

## What is tested (17 tests)

`tests/test_detector.py`, the detector:
- photos load as 3 channels of decimals from 0 to 1 (lesson 1)
- each separate plant is found, and specks smaller than `MIN_AREA` are ignored (lesson 2)
- each plant gets 8 features, and a filled square has solidity close to 1 (lesson 3)
- `detect()` returns box, label, confidence and area (lessons 6 and 9)
- the weed threshold: 60% of votes say weed → "weed" at 0.5 but "crop" at 0.65 (lesson 10)

`tests/test_web.py`, the web app:
- the page has an upload form; no photo or a .txt file gives a friendly message (lesson 7)
- one table row per plant; saving writes your answers; **saving twice replaces** the photo's rows instead of duplicating them; made-up file names are refused (lesson 11)
- Retrain with no labels explains why; Retrain saves version 1 and uses it; switching back to version 1 works; nonsense versions are refused (lessons 13 and 14)

## Run the tests

From the `weed-app` folder (the server can keep running):

```
.venv\Scripts\python.exe -m pytest
```

You should see `17 passed`. For one line per test, add `-v`:

```
.venv\Scripts\python.exe -m pytest -v
```

## Reading a failing test

On the very first run, one test failed. Here is the real output:

```
    def test_use_version_refuses_nonsense(client):
        for bad in ["abc", "99", ""]:
            page = client.post("/use_version", data={"version": bad}).data.decode()
>           assert "That model version doesn't exist." in page
E           assert "That model version doesn't exist." in '<!DOCTYPE html>...
                   <p class="error">That model version doesn&#39;t exist.</p>...'
FAILED tests/test_web.py::test_use_version_refuses_nonsense
1 failed, 16 passed
```

How to read it:
1. **The last line** names the test that failed.
2. **`>`** points at the line that failed.
3. **`E`** lines show what was expected and what was actually there.

Here the page said `doesn&#39;t`, not `doesn't`. Jinja turns `'` into `&#39;` on purpose (this is "escaping", so text can never break the HTML), and the browser shows it as `'` again. **The app was right and the test was wrong**, so I fixed the test with `html.unescape(page)`.

That's a useful lesson in itself: when a test fails, first ask whether the bug is in the code or in the test.

## Try it yourself: catch a bug

1. In `web/app.py`, in `save()`, change `"w"` to `"a"` in `open(LABELS_FILE, "w", ...)`. That brings back the old "duplicates" bug.
2. Run the tests. `test_saving_the_same_photo_twice_replaces_instead_of_duplicating` fails with `assert 5 == 2`: 2 rows were expected, but 5 were found. The file now holds header, 2 rows, header, 2 rows, and the test skips only the first line, so the second header counts as a row.
3. Change it back to `"w"` and run the tests again: all 17 pass.

From now on, after any change: **run the tests before you trust it.**
