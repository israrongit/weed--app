"""Draw the result picture: a coloured, numbered box per plant (lessons 9 and 11).

Moved out of app.py in lesson 33. This module only knows HOW to draw.
WHAT to draw and WHERE to save it are passed in as arguments by app.py.
"""

from PIL import Image, ImageDraw, ImageFont

GREEN = (0, 255, 0)      # sure crop
RED = (255, 0, 0)        # sure weed
YELLOW = (255, 220, 0)   # unsure: please check yourself


def draw_boxes(photo_path, plants, result_path, sure):
    """Draw a box and a label like "#3 weed 97%" for each plant, and save the picture.

    sure: the confidence (0..1) from which a plant counts as "sure" (lesson 9).
    """
    picture = Image.open(photo_path).convert("RGB")
    pen = ImageDraw.Draw(picture)
    font = ImageFont.load_default(size=max(14, picture.width // 60))   # text size grows with the photo

    for number, p in enumerate(plants, start=1):
        top, left, bottom, right = p["box"]
        is_sure = p["confidence"] >= sure
        if not is_sure:
            colour = YELLOW
        elif p["label"] == "crop":
            colour = GREEN
        else:
            colour = RED
        pen.rectangle([left, top, right, bottom], outline=colour, width=3)

        # Label text, e.g. "#3 weed 97%", or "#3 weed? 55%" when unsure.
        # The number matches the row in the correction table under the picture (lesson 11).
        text = f"#{number} {p['label']}{'' if is_sure else '?'} {p['confidence']:.0%}"
        text_y = max(0, top - font.size - 4)        # just above the box, but not off the picture
        text_x = min(left, picture.width - pen.textlength(text, font=font) - 4)   # not off the right edge
        pen.text((text_x, text_y), text, fill=colour, font=font,
                 stroke_width=2, stroke_fill=(0, 0, 0))   # black outline makes it readable on any background

    picture.save(result_path)
