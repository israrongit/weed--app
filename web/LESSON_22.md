# Lesson 22: A password for the app

## The problem

Since lesson 18 the app can run on your Wi-Fi, but anyone on that Wi-Fi could upload photos, change your labels or click Retrain. Now it asks for a password first.

## Four ideas

**1. Never store the password itself, only its hash.**
A *hash* is a scrambled fingerprint of the password:
- The same password always gives a hash that matches.
- You can't turn the hash back into the password.

So the app stores only the hash. When you log in, it checks whether what you typed matches. Here is a real stored hash from my test:
```
scrypt:32768:8:1$Gfn2LdJwNelGw...
```
- `scrypt` is the method, and it is **deliberately slow**: guessing millions of passwords would take ages.
- The random part after `$` is the **salt**: two people with the same password still get different hashes.

If someone copies `password_hash.txt`, they still don't know your password.

**2. Sessions and cookies.**
The web has no memory (lesson 11), so how does the app remember that you logged in? After the right password, Flask gives your browser a small note called a **cookie**: "logged_in = True". The browser sends that note back with every request.

**3. The secret key.**
Couldn't someone just write "logged_in = True" on their own note? No: Flask **signs** the cookie with a secret key that only the server knows. A fake or changed note fails the signature check. The app makes a new random key on every start, so **restarting the server logs everyone out**, including when the debug server restarts after you save `app.py`.

**4. One check before every page.**
`@app.before_request` runs before *every* request. If you're not logged in and the page isn't `/login`, the app sends you to `/login`. That way no route can forget the check, and new routes are protected automatically. (It works the same way as lesson 14's context processor.)

## What was added

| File | What |
|---|---|
| `web/set_password.py` | asks for a password twice (hidden while typing, at least 8 characters) and saves its **hash** to `web/password_hash.txt` |
| `web/app.py` | `secret_key`, `require_login()` (before every request), the `/login` and `/logout` routes |
| `web/templates/login.html` | the login page (`type="password"` shows dots) |
| `index.html` | a **Log out** button, top right |
| `.gitignore` | `web/password_hash.txt` stays out of git |
| `tests/` | the test browser now logs in first, plus 4 new tests: 24 in total, all passing |

## Try it

1. Set your password (run from the `weed-app` folder):
   ```
   .venv\Scripts\python.exe web\set_password.py
   ```
   Nothing appears while you type: that's `getpass` hiding it. Type it twice. Run the same command again any time to change it.
2. Start the app: `.venv\Scripts\python.exe web\serve.py` (or `web\app.py`).
3. Open the page: you land on **Log in**. Try a wrong password first, then the right one.
4. Click **Log out** (top right), then go to http://127.0.0.1:8080/labels directly: you're sent back to the login page.

Forgot the password? Just run `set_password.py` again. Before you set one, the login page tells you how.

## What it does NOT protect against

- **Someone listening on the Wi-Fi.** Over `http://` the password travels unencrypted. On your home Wi-Fi that's acceptable; on the internet you'd need **HTTPS**.
- **Endless guessing.** There's no limit on wrong attempts. A long password (12+ characters) makes guessing hopeless anyway.
- **One password for everyone.** There are no separate users. Everyone who knows the password can do everything.

So the rule from lesson 18 still holds: **home Wi-Fi only.** Now with a lock on the door.

## New words

| Word | Meaning |
|---|---|
| **hash** | a one-way scrambled fingerprint of a password |
| **salt** | random extra text mixed in, so equal passwords get different hashes |
| **cookie** | a small note the browser keeps and sends back on every request |
| **session** | Flask's cookie-based memory: `session["logged_in"] = True` |
| **secret key** | signs the cookie, so it can't be faked |
| **redirect (302)** | "go to this other page instead" |
