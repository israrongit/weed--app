// Lesson 25: faster labelling. This is JavaScript: it runs IN THE BROWSER, after the page arrived.
// Python (app.py) runs on the server and builds the page; JavaScript reacts to your clicks on it.
// Nothing here saves anything: you still click "Save my labels" to send the form to the server.

// Which plant was clicked? x, y = the click position in PHOTO pixels.
// boxes = [{number: 3, top: 10, left: 20, bottom: 50, right: 80}, ...]
// If boxes overlap, the smallest one wins (a small plant inside a big box is the one you aimed at).
// Returns the plant number, or null if the click wasn't inside any box.
function findPlant(x, y, boxes) {
  let best = null;
  let bestArea = Infinity;
  for (const box of boxes) {
    const inside = x >= box.left && x <= box.right && y >= box.top && y <= box.bottom;
    const area = (box.right - box.left) * (box.bottom - box.top);
    if (inside && area < bestArea) {
      best = box.number;
      bestArea = area;
    }
  }
  return best;
}

// Choose "crop" or "weed" in the radio buttons of plant `number`.
function choose(number, label) {
  document.querySelector(`input[name="label_${number}"][value="${label}"]`).checked = true;
}

// Which answer is selected now for plant `number`? ("crop" or "weed")
function chosen(number) {
  return document.querySelector(`input[name="label_${number}"]:checked`).value;
}

function setUpLabelling() {
  const picture = document.getElementById("result-picture");
  const rows = document.querySelectorAll("tr[data-box]");      // one table row per plant
  const status = document.getElementById("label-status");
  if (!picture || rows.length === 0) {
    return;                                                     // no result on this page
  }

  // Read each plant's box from the table row: data-box="top,left,bottom,right"
  const boxes = [];
  for (const row of rows) {
    const [top, left, bottom, right] = row.dataset.box.split(",").map(Number);
    boxes.push({ number: Number(row.dataset.number), top, left, bottom, right });
  }

  // 1. "All crop" / "All weed" buttons
  for (const button of document.querySelectorAll("button[data-all]")) {
    button.addEventListener("click", () => {
      const label = button.dataset.all;                         // "crop" or "weed"
      for (const box of boxes) {
        choose(box.number, label);
      }
      status.textContent = `All ${boxes.length} plants set to ${label}. Not saved yet.`;
    });
  }

  // 2. Click a box on the picture → flip that plant
  picture.addEventListener("click", (event) => {
    // The picture is shown smaller than the photo really is, so scale the click position
    // from screen pixels back to photo pixels (the boxes are in photo pixels).
    const scale = picture.naturalWidth / picture.clientWidth;
    const number = findPlant(event.offsetX * scale, event.offsetY * scale, boxes);
    if (number === null) {
      status.textContent = "No plant there. Click inside a box.";
      return;
    }
    const newLabel = chosen(number) === "crop" ? "weed" : "crop";
    choose(number, newLabel);
    status.textContent = `Plant #${number} is now ${newLabel}. Not saved yet.`;
  });
}

// In the browser: set things up once the page is loaded.
// In the test (Node.js), there's no page: just share findPlant with the test.
if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", setUpLabelling);
} else {
  module.exports = { findPlant };
}
