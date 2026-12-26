# Lesson 25: Faster labelling (a first taste of JavaScript)

## Why

The model needs many more labelled photos with weeds (lesson 16). Labelling a photo with 30 plants by finding each number in the table is slow. Now there are two shortcuts:

1. **Click a box in the picture** to flip that plant: crop ↔ weed.
2. **All crop / All weed** buttons: start with the most common answer, then fix the few that differ.

Nothing is saved until you click **Save my labels**, just like before.

## Python vs JavaScript

| | Python (`app.py`) | JavaScript (`labelling.js`) |
|---|---|---|
| Runs | on the **server** | in the **browser**, on your computer or phone |
| When | when a request arrives | after the page has arrived, when you click |
| Job | build the page, save files, train models | react to clicks right away, without asking the server |

Flipping a radio button doesn't need the server, so it's a job for JavaScript: instant, with no page reload.

## How the click works

1. Python puts each plant's box into its table row, invisibly: `<tr data-number="3" data-box="40,120,95,180">` (top, left, bottom, right).
2. JavaScript reads those boxes when the page has loaded (`DOMContentLoaded`).
3. You click the picture. The browser gives the click position on the **screen**. The picture is usually shown **smaller** than the photo really is, so JavaScript scales it back:
   ```
   scale = photo width / shown width       e.g. 1600 / 800 = 2
   photo x = screen x × scale              e.g. click at 125 → photo pixel 250
   ```
4. `findPlant(x, y, boxes)` looks for the box containing that point. If boxes overlap, the **smallest** wins: a small weed inside a big crop's box is probably what you aimed at.
5. That plant's other radio button gets selected, and a short line confirms it: *"Plant #3 is now weed. Not saved yet."*

## New words

| Word | Meaning |
|---|---|
| **JavaScript** | the programming language browsers run |
| **event listener** | "when *this* happens (a click), run *that* function": `addEventListener("click", ...)` |
| **`id="..."`** | a unique name for one element, so JavaScript can find it (`getElementById`) |
| **`data-...` attributes** | extra information on an HTML element, invisible on the page, readable by JavaScript (`row.dataset.box`) |
| **`type="button"`** | a button that only runs JavaScript. A plain button inside a form would **send** the form. |

## Files

| File | What changed |
|---|---|
| `web/static/labelling.js` | **new**: `findPlant`, the two buttons and the click-to-flip |
| `web/app.py` | each table row also gets `box` (one line) |
| `templates/index.html` | `id` on the picture, `data-` on the rows, the 2 buttons, a status line, loading the script |
| `tests/test_labelling_js.py` | **new**: 4 tests. Node.js runs `findPlant` (inside, overlapping, outside), and the page has what the script needs. Skipped if Node.js isn't installed. |

35 tests in total, all passing. I also ran the button and click code once against a small pretend page in Node.js: clicking flips the right plant (with the scaling), a click outside every box changes nothing, and both "All" buttons work.

## Try it (the only thing not yet tested in a real browser)

1. Start the app, log in and upload a photo.
2. Click inside a box: the plant's answer in the table flips, and a line under the buttons confirms it.
3. Click **All weed**: every row switches to weed. Now click only the crops in the picture.
4. Click **Save my labels**.

If a click flips the wrong plant, tell me which photo and which box, and we'll look at it together.
