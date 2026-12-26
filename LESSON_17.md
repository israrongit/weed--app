# Lesson 17: Version control with git

## The problem

Today, if you change `app.py` and break something, the only way back is to remember what it said before. **git** fixes that. It saves **snapshots** of your project, and you can always look at an old one or go back to it.

(You already know this idea from lesson 14: model versions. git does the same for your *code*.)

## Five words

| Word | Meaning |
|---|---|
| **repository** (repo) | A folder that git watches. The history lives in the hidden `.git` folder. This folder is already a repo, but with 0 snapshots so far. |
| **commit** | One snapshot of your files, with a short message saying what changed, e.g. "Add labels-per-photo page". |
| **staging** (`git add`) | Choosing which changes go into the next commit. It works like putting items in a box before sealing it. |
| **.gitignore** | A list of files git should never save. |
| **diff** | What changed: lines starting with `-` were removed, lines starting with `+` were added. |

## What git saves (and what it ignores)

I created `.gitignore` in this folder. It **ignores**:
- `.venv/`: big, and pip can rebuild it
- `detector/data/cwfid/`: 87 MB, and its licence doesn't allow sharing it again
- `detector/models/`: binary files you can rebuild with the notebooks or the Retrain button
- `web/static/uploads/`: overwritten on every upload
- automatic leftovers: `__pycache__/`, `.pytest_cache/`, `.ipynb_checkpoints/`

That leaves **33 files, about 1.5 MB**: your code, notebooks, lessons, tests, sample photos and **`my_labels.csv`**. Your labels are real work, so they belong in the history.

## Step 1: tell git who you are (once per computer)

Every commit records who made it. Type your own name and email in the quotes:

```
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

## Step 2: your first commit

Run these in the `weed-app` folder:

```
git status
git add .
git status
git commit -m "Weed app after lesson 16"
git log --oneline
```

What you should see:
- The first `git status` lists the files in red under "Untracked files": git sees them but doesn't save them yet.
- `git add .` stages everything not in `.gitignore`. The second `git status` lists the files in green: they're "in the box".
- `git commit` seals the box and prints something like `33 files changed`.
- `git log --oneline` shows one line: a short ID (e.g. `a1b2c3d`) and your message.

## Step 3: change, compare, commit

1. In `web/templates/index.html`, change `<h1>Weed Detector</h1>` to `<h1>My Weed Detector</h1>` and save.
2. Run `git status`: `index.html` is listed as **modified**.
3. Run `git diff`. You see:
   ```
   -  <h1>Weed Detector</h1>
   +  <h1>My Weed Detector</h1>
   ```
4. Now decide.
   - **Keep it:** `git commit -am "Rename page title"` (`-a` = stage all modified files, `-m` = message). `git log --oneline` now shows 2 lines.
   - **Undo it:** `git restore web/templates/index.html` puts the file back to the last commit. Careful: an un-committed change is gone for good.

## A good habit (with lesson 15)

After each small step:
1. `.venv\Scripts\python.exe -m pytest`: everything still works?
2. `git add .` and `git commit -m "what I did"`: save the snapshot.

**Small commits with clear messages** make the history easy to read, and each one is a safe point to go back to.

## Useful commands

| Command | What it does |
|---|---|
| `git status` | What changed since the last commit? |
| `git diff` | Show the exact lines that changed |
| `git add .` | Stage all changes |
| `git commit -m "..."` | Save a snapshot |
| `git log --oneline` | List all snapshots |
| `git restore <file>` | Throw away un-committed changes to a file |
| `git show <id>` | Show what changed in one old commit |
