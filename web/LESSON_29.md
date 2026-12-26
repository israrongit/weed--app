# Lesson 29: Logging (the app's diary) and a friendly error page

## The problem

Since lesson 18 you run the app with waitress. When something breaks, waitress shows only "Internal Server Error", on purpose, because error details can reveal secrets to visitors. But then **nobody** knows what went wrong, not even you.

The fix used by every real app: a **log**, a diary file where the app writes one line about each thing it does, and the full details of every error.

## What a log looks like

`logs/app.log` (the first lines are from my test):
```
2026-12-22 05:38:24,918 INFO    Serving on http://127.0.0.1:8080
2026-12-22 05:38:25,862 WARNING Wrong password from 127.0.0.1
2026-12-22 05:38:26,108 INFO    Login from 127.0.0.1
```
Each line has **when**, **how serious** and **what**.

## Log levels: how serious is it?

| Level | Meaning | In our app |
|---|---|---|
| `INFO` | normal, good to know | login, upload, save, retrain, switch version, delete |
| `WARNING` | not broken, but worth a look | a wrong password |
| `ERROR` | something failed | a crash, with the full **traceback** (the list of functions that led to the error) |

## What the app writes

| Action | Example line |
|---|---|
| Upload | `Upload 'field.jpg' as 20261222-093015-a3f9.jpg: 4 weeds, 2 crops, 1 unsure` |
| Save labels | `Saved 7 labels for 20261222-093015-a3f9.jpg (2 corrected)` |
| Retrain | `Retrained version 2 on 120 plants: accuracy 61% vs baseline 55%` |
| Switch version | `Switched to model version 1` |
| Delete | `Deleted photo 20261222-093015-a3f9.jpg ('field.jpg')` |
| Login / wrong password | `Login from 127.0.0.1` / `Wrong password from 192.168.1.40` |
| A crash | `ERROR Exception on / [POST]`, followed by the traceback |

**Never log secrets.** A wrong *typed* password is never written, only *that* it happened and from which address. A test checks this.

Bonus: the log is also a history of your model, e.g. how its accuracy changed with every retrain.

## The friendly error page

When a page crashes:
- the **visitor** sees: *"Sorry, something went wrong. The details were written to logs/app.log: please send me the last lines."*
- the **log** gets the full error, from Flask, automatically.

That's `@app.errorhandler(500)`. **500** is the code for "the server had a problem", like 404 "not found" and 405 "wrong method".

## How it's set up

- `log = logging.getLogger("weedapp")`: the app's own logger. `log.info(...)` writes a line.
- `set_up_logging()` decides **where** lines go: the file `logs/app.log` *and* the terminal. All loggers (ours, Flask's errors, waitress's) pass their lines up to one shared **root** logger, so one setup catches everything.
- `serve.py` calls `set_up_logging()` when it starts. The tests don't, so they never write to your log file. They catch the lines in memory with pytest's `caplog`.
- The debug server (`app.py`) shows its own detailed error pages instead, which is fine while building.

## Tested

3 new tests, 44 in total, all passing:
- upload and wrong password are logged, and the typed password is not
- **a crash on purpose** (the detector is swapped for one that always fails) gives status 500 and the friendly page, with the real reason in the log but not on the page
- `set_up_logging()` writes correctly formatted lines to the file

I also ran the real `serve.py` once: the three lines above appeared in `logs/app.log`.

## Good to know

- `logs/` is ignored by git (it's yours, not code), but `backup.py` includes it.
- The file grows by one short line per action, about 1 MB after several thousand uploads. You can delete `logs/app.log` any time; it's made again.
- **If something breaks:** open `logs/app.log`, scroll to the bottom, and send me the last 20 lines.
