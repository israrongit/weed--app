# Lesson 18: Run it properly, with waitress (and on your phone)

## Why not `python web\app.py`?

`app.run(debug=True)` starts Flask's **development server**. It's great for learning, but:

| | Debug server (`app.py`) | waitress (`serve.py`) |
|---|---|---|
| Made for | one person testing | real use |
| Visitors at once | handles them poorly | 4 at the same time (`threads=4`) |
| Error page | shows a debug console that can **run Python code on your computer** | shows a plain "Internal Server Error" |
| Restarts when you save code | yes | no (restart it yourself) |
| Address | http://127.0.0.1:5000 | http://127.0.0.1:8080 |

Rule: **debug server while building, waitress while using.** Both run the very same `app`.

## Three new words

- **host:** which network the server listens on.
  - `127.0.0.1` ("localhost") = only this computer can connect.
  - `0.0.0.0` = every network card, so other devices on your Wi-Fi can connect too.
- **port:** a "door number" on the computer. One computer can run many servers, each behind its own door: 5000 for the debug server, 8080 for waitress.
- **local IP address:** your computer's address *inside* your home Wi-Fi, e.g. `192.168.1.23`. Your phone uses it to find the computer. It only works on the same Wi-Fi, not from the internet.

## The new file: `web/serve.py`

```python
from waitress import serve
from app import app          # the same Flask app

serve(app, host=host, port=8080, threads=4)
```

Importing `app` does **not** start the debug server, because `app.run()` sits under `if __name__ == "__main__":`. That only runs when you start `app.py` directly. This is why that line was there from lesson 7.

`wifi_address()` finds your local IP address, so you don't have to look it up.

## Try it: this computer only

From the `weed-app` folder:

```
.venv\Scripts\python.exe web\serve.py
```

It prints `Open: http://127.0.0.1:8080`. Open that address: it's the same app. Stop it with Ctrl + C.

## Try it: on your phone

```
.venv\Scripts\python.exe web\serve.py lan
```

It prints something like `On your phone (same Wi-Fi), open: http://192.168.1.23:8080`. (That's the address I found on your computer today. It can change when you reconnect to Wi-Fi.)

1. **Windows Firewall** may ask: *"Allow Python to communicate on these networks?"* Tick **Private networks** only, then click Allow. The firewall is a guard that blocks incoming connections unless you allow them.
2. On your phone, connect to the **same Wi-Fi**, open the address in the browser, and upload a photo. Most phones let you take one with the camera right from the upload button.
3. If the phone can't connect: check it's on the same Wi-Fi (not mobile data), and that the Wi-Fi is set as a **Private** network in Windows.

## ⚠️ Safety

*(Lesson 22 added a password since then. The rest of this warning still applies: plain http and one shared password.)*

The app has **no login**. With `lan`, anyone on the same Wi-Fi could upload photos, save labels or click Retrain. So:
- use `lan` only on your **home** Wi-Fi, never in a café, school or office
- stop the server (Ctrl + C) when you're done

Putting the app on the real internet would need much more: a login, HTTPS and a hosting service. That's a separate project.

## What changed

- Installed: `waitress` 3.0.2
- New: `web/serve.py`
- Not changed: `app.py`, the tests (still 20 passing)
- Tested: `/` → 200, `/labels` → the per-photo table, an unknown page → 404
