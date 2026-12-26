# Lesson 7: Your first web page

Until now, everything ran inside notebooks. In this lesson the detector gets a **web page**:
you open it in your browser, choose a photo, click a button, and see the photo with green
(crop) and red (weed) boxes.

It only runs **on your own computer**. Nothing is put on the internet.

---

## The files

```
web/
├── app.py                 ← the Python side (the "server")
├── templates/
│   └── index.html         ← the page the browser shows
└── static/
    └── uploads/           ← uploaded photos and results are saved here
```

The web app uses two things from lesson 6: `detector/weed_detector.py` and
`detector/models/weed_tree.joblib`. That's why we built them.

---

## Concept 1: Browser and server

A website always involves two programs talking to each other:

- the **browser** (Chrome, Edge…): it **asks** for pages and shows them
- the **server**: it **answers** with pages. Here the server is `app.py`, running on your computer

Each question is a **request**; each answer is a **response**.

```
 Browser                                   Server (app.py)
   │  request: "give me the page /"          │
   │ ───────────────────────────────────────►│
   │  response: the HTML page                │
   │ ◄───────────────────────────────────────│
   │                                         │
   │  request: "here is a photo" (+ file)    │
   │ ───────────────────────────────────────►│  → detect() → draw boxes
   │  response: page with the result picture │
   │ ◄───────────────────────────────────────│
```

**`http://127.0.0.1:5000`** is the server's address:
- `127.0.0.1` means **"this computer"**
- `5000` is the **port**, like a door number. Flask uses door 5000.

---

## Concept 2: GET and POST

A request comes with a **method** that says what kind of request it is:

| Method | Meaning | When it happens here |
|---|---|---|
| **GET** | "please give me the page" | you open the address in the browser |
| **POST** | "I'm sending you data" | you click **Find weeds** with a photo |

---

## Concept 3: Route

A **route** connects a **web address** to a **Python function**. In `app.py`:

```python
@app.route("/", methods=["GET", "POST"])
def home():
    ...
```

The `@app.route(...)` line is a **decorator**: it tells Flask *"when someone asks for `/`, run
`home()` and send back whatever it returns"*. `/` is the **main page** of the site.

Inside `home()`, `request.method` tells us whether it was a GET or a POST:
- **GET** → send back the empty page with the form
- **POST** → take the photo, run `detect()`, draw boxes, send back the page with the result

---

## Concept 4: The HTML form (uploading a file)

In `templates/index.html`:

```html
<form method="post" enctype="multipart/form-data">
  <input type="file" name="photo" ...>
  <button type="submit">Find weeds</button>
</form>
```

- `method="post"` → clicking the button sends a **POST** request
- `enctype="multipart/form-data"` → required when sending **files**
- `name="photo"` → the label of the file. In Python we get it with `request.files.get("photo")`

---

## Concept 5: Templates (filling in the page)

`index.html` isn't plain HTML. It has **gaps** that Flask fills in before sending it. The tool that does
this is called **Jinja**:

| Jinja | Meaning |
|---|---|
| `{{ n_weeds }}` | put the value of `n_weeds` here |
| `{% if error %} … {% endif %}` | only show this part if there is an error |
| `{# … #}` | a comment that is never sent to the browser |

In Python, `render_template("index.html", n_weeds=11, ...)` fills the gaps and returns the
finished page.

---

## Concept 6: The `static` folder

Pictures the browser should be able to load go into **`static/`**. Our result picture is saved
at `static/uploads/result.png`, and the page shows it with an `<img>` tag.

The result always has the same name, so the browser might show an **old copy** it remembered.
Adding `?v=<current time>` to the address makes every result look "new" to the browser, so it
always fetches the latest one.

---

## What happens when you click "Find weeds"

`home()` in `app.py`, step by step:

1. **Check** a photo was chosen and is JPG, PNG or WebP. If not, show a red message.
2. **Save** it as `static/uploads/photo.<type>`.
3. **Detect:** `weed_detector.detect(photo_path, model)`. This is lesson 6's one function.
4. **Draw** a green box per crop and a red box per weed with **Pillow** (`draw_boxes`), and save
   it as `result.png`.
5. **Answer** with the page, now showing the counts and the result picture.

The model is loaded **once**, when the server starts, not on every upload. Loading is quick, but
there's no reason to repeat it.

---

## Run it

1. Open a terminal in VS Code (**Terminal → New Terminal**). It opens in the `weed-app` folder.
2. Start the server:
   ```
   .venv\Scripts\python.exe web\app.py
   ```
3. You should see something like:
   ```
    * Serving Flask app 'app'
    * Debug mode: on
    * Running on http://127.0.0.1:5000
   ```
   The terminal now **stays busy**. That's the server waiting for requests.
4. Open **http://127.0.0.1:5000** in your browser.
5. **To stop the server:** click in the terminal and press **Ctrl + C**.

**About the "WARNING: This is a development server" line:** that's normal. Flask's built-in
server is meant for learning and testing on your own computer, which is exactly what we're doing.

---

## Try it: what you should see

| Upload | What you should see |
|---|---|
| *(nothing, just click the button)* | red message: *Please choose a photo first.* |
| any `.txt` or `.pdf` file | red message: *Please upload a JPG, PNG or WebP photo.* |
| `detector/data/cwfid/images/003_image.png` | **"Result: 11 weeds, 8 crops"**, the same as lesson 6. Feathery carrots get green boxes, broad-leaved weeds red. *(After lesson 8 the app uses the random forest: **15 weeds, 4 crops**. After lesson 9 the line also counts unsure plants: **11 weeds, 2 crops, 6 unsure**.)* |
| `detector/images/sample2.jpg` | **"66 weeds, 0 crops"**: the model only knows carrots (lesson 6) |
| `detector/images/sample crop.webp` | **"2 weeds, 0 crops"**: the side-view photo merges into one big blob (lesson 2) |

Also watch the **terminal**: every request prints a line, like
`"POST / HTTP/1.1" 200`. `200` means "OK".

**Try changing something:** open `templates/index.html`, change the `<h1>` text, save it and
refresh the browser. With `debug=True`, Flask picks up the change without a restart.

---

## Things that commonly go wrong

- **"This site can't be reached"**: the server isn't running. Start it (step 2) and keep the
  terminal open.
- **"Address already in use" / port 5000 busy**: another copy is still running. Find that terminal
  and press Ctrl + C.
- **`ModuleNotFoundError: No module named 'flask'`**: you used a different Python. Use
  `.venv\Scripts\python.exe`, not just `python`.
- **`FileNotFoundError ... weed_tree.joblib`**: run lesson 6 first. It creates the model file.

---

## Recap

| Idea | Meaning |
|---|---|
| **Browser / server** | the browser asks, the server answers |
| **Request / response** | one question, one answer |
| **127.0.0.1:5000** | "this computer", door 5000 |
| **GET / POST** | "give me the page" / "here is data" |
| **Route** | `@app.route("/")` connects an address to a Python function |
| **Form** | `<form method="post" enctype="multipart/form-data">` sends a file |
| **Template** | HTML with Jinja gaps `{{ }}` that Flask fills in |
| **static/** | files the browser can load directly, like our result picture |

The detector is now a real (small) web app: **photo in → boxes out, in the browser**.
