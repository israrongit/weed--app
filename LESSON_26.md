# Lesson 26: Hands-on run-through

No new code this time. **You** use everything we built, step by step. After each step, compare with **"You should see"**. If something looks different, stop and tell me the step number and what you saw.

Run all commands in a terminal in the `weed-app` folder.

---

## Part A: Start up

**Step 1: Set your password** (lesson 22)
```
.venv\Scripts\python.exe web\set_password.py
```
Type a password of at least 8 characters, twice. Nothing appears while you type: that's on purpose.
✅ You should see: `Password saved (as a hash) in ...password_hash.txt`

**Step 2: Start the server** (lesson 18). Ask me to start it, or do it yourself:
```
.venv\Scripts\python.exe web\serve.py
```
✅ You should see: `Open: http://127.0.0.1:8080`. The terminal then stays busy: that's the server running.

**Step 3: Log in** (lesson 22). Open http://127.0.0.1:8080.
- First type a **wrong** password → ✅ "Wrong password."
- Then the right one → ✅ the upload page, with a **Log out** button at the top right.

---

## Part B: Label a photo

**Step 4: Upload** (lessons 7, 9, 23). Choose a **top-down** photo with several weeds and click **Find weeds**.
✅ You should see: the photo with numbered boxes (green = crop, red = weed, yellow = unsure), a line like "Result: 4 weeds, 2 crops, 3 unsure", and the correction table below.

**Step 5: Fast labelling** (lesson 25)
- Click **All crop** → ✅ every row says crop, and the line next to the buttons says "All N plants set to crop. Not saved yet."
- Click inside a **weed's box** in the picture → ✅ its row flips to weed, with "Plant #N is now weed. Not saved yet."
- Click on bare soil → ✅ "No plant there. Click inside a box."

**Step 6: Save** (lessons 11, 24). Click **Save my labels**.
✅ You should see: a green message "Saved N plants for "<your file name>" (M corrected)...", the same photo still on screen, and your answers still selected.

**Step 7: Repeat steps 4–6 for 3–5 more photos.** This is the step that really improves the model. Prefer photos with **several weeds** each.

---

## Part C: Check and retrain

**Step 8: My photos** (lesson 23). Click **My photos**.
✅ You should see: one row per upload, newest first, each with a small result picture and its counts. Click **Open** on an older one → ✅ it appears again, ready to label.

**Step 9: Labels per photo** (lesson 16). Click **Check my labels per photo**.
✅ You should see: your new photos in the table. If the red hint "40 of your 53 weeds come from one photo" has a **lower** first number than before, your new weeds are helping.

**Step 10: Retrain** (lessons 13, 14). Click **Retrain model on my N labels**.
✅ You should see, after a few seconds: "Retrained on N plants from M photos. Saved as version 1, which is now in use." and three score lines. The question that matters: does **"New model"** beat **"Baseline"**?

**Step 11: Model versions** (lesson 14). Open **Model versions**.
✅ You should see: v1 "in use", yellow if it didn't beat the baseline. (A second Retrain makes v2; then **Use** switches between them.)

**Step 12: Log out.** Click **Log out**, then open http://127.0.0.1:8080/history directly.
✅ You should see: the login page, not your photos.

Stop the server: click in its terminal and press **Ctrl + C** (or ask me).

---

## Part D: Check and save your work

**Step 13: Run the tests** (lesson 15)
```
.venv\Scripts\python.exe -m pytest
```
✅ You should see: `35 passed`.

**Step 14: Your first git snapshot** (lesson 17). Only the first time, tell git who you are (type your own name and email):
```
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```
Then:
```
git add .
git status
git commit -m "Weed app after lesson 26"
git log --oneline
```
✅ You should see: `git status` lists files in green (code, notebooks, lessons, `my_labels.csv`), but **not** `.venv`, the models, uploads or `password_hash.txt`, because `.gitignore` keeps them out. `git log` shows one line with your message.

---

## When you're done, tell me

1. Did any step look different from "You should see"? Give the step number and what you saw.
2. The three score lines from step 10 (new model, model's answers, baseline).
3. The first line of the hint from step 9, if there still is one.

With those, we'll decide together what comes next.
