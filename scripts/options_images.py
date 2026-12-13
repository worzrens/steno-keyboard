"""Compose the two design-study sheets from the viewer stills in renders/options/shots.

usage: python scripts/options_images.py   writes renders/option1_separate_rows.png
                                          and renders/option2_18650.png

The stills come from the pages that scripts/options.py writes: open one, call
window.asmOnly([...]) to choose the parts, window.asmGo(t) and window.asmView(...)
to place the camera, then window.asmShot(width, height, name, port) to post a PNG
to a small local server that saves it as shots/<name>.png.
"""
from PIL import Image, ImageDraw, ImageFont

from paths import RENDERS

SHOTS = RENDERS / "options" / "shots"
BACK, PANEL, INK, MUTED, ACCENT = (23, 24, 26), (34, 36, 40), (236, 235, 232), (154, 158, 164), (255, 138, 61)
WIDTH = 1600


def font(size, bold=False):
    return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)


def still(name, width):
    """A viewer still on the dark background, scaled to `width`."""
    im = Image.open(SHOTS / f"{name}.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, BACK + (255,))
    bg.alpha_composite(im)
    return bg.convert("RGB").resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def sheet(title, subtitle, panels):
    """Stack (caption, image) panels under a title."""
    margin, gap = 40, 26
    rows = [(cap, img) for cap, img in panels]
    height = 150 + sum(img.height + 60 + gap for _, img in rows) + margin
    out = Image.new("RGB", (WIDTH, height), BACK)
    d = ImageDraw.Draw(out)
    d.text((margin, 30), title, font=font(44, True), fill=INK)
    d.text((margin, 92), subtitle, font=font(24), fill=MUTED)
    y = 150
    for cap, img in rows:
        d.text((margin, y + 8), cap, font=font(28, True), fill=ACCENT)
        out.paste(img, ((WIDTH - img.width) // 2, y + 56))
        y += img.height + 60 + gap
    return out


def pins_picture():
    """The Feather with every header pin's job, for the study with rows on each half."""
    im = Image.new("RGB", (1500, 1000), (250, 250, 248))
    d = ImageDraw.Draw(im)
    left = ["RST", "3V", "AREF", "GND", "A0", "A1", "A2", "A3", "A4", "A5", "SCK", "MO", "MI", "RX", "TX", "D2"]
    right = ["BAT", "EN", "USB", "13", "12", "11", "10", "9", "6", "5", "SCL", "SDA"]
    jobs_left = {"3V": "OLED + touchpad power", "GND": "OLED + touchpad ground",
                 "A0": "C0 (left)", "A1": "C1 (left)", "A2": "C2 (left)", "A3": "C3 (left)", "A4": "C4 (left)",
                 "A5": "I2C SDA (screen, touchpad)", "SCK": "touchpad RDY", "MO": "touchpad NRST",
                 "MI": "R0 (left)", "RX": "R1 (left)", "TX": "R2 (left)", "D2": "I2C SCL (screen, touchpad)"}
    jobs_right = {"13": "C10 (right)", "12": "C9 (right)", "11": "C8 (right)", "10": "C7 (right)",
                  "9": "C6 (right)", "6": "C5 (right)", "5": "R0 (right)", "SCL": "R1 (right)",
                  "SDA": "R2 (right)", "EN": "optional power switch to GND"}
    colours = {"left": (31, 95, 208), "right": (217, 86, 11), "bus": (90, 90, 96), "free": (190, 190, 190)}

    def colour(job):
        if not job:
            return colours["free"]
        if "(left)" in job:
            return colours["left"]
        if "(right)" in job:
            return colours["right"]
        return colours["bus"]

    d.text((30, 20), "Option 1: rows on each half. Feather from the top, USB end up", font=font(34), fill=(0, 0, 0))
    d.rectangle([560, 90, 940, 960], outline="black", width=4, fill=(238, 242, 245))
    d.rectangle([700, 74, 800, 140], outline="black", width=3, fill=(187, 187, 187))
    d.text((750, 170), "USB", font=font(26), fill="black", anchor="mm")
    step = 870 / 16
    for names, jobs, x, anchor, first in ((left, jobs_left, 590, "r", 6.35), (right, jobs_right, 910, "l", 16.51)):
        for i, name in enumerate(names):
            y = 90 + (first + i * 2.54) * 870 / 50.8
            job = jobs.get(name, "")
            c = colour(job)
            d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=c, outline="black")
            on_left = anchor == "r"
            d.text((x + (22 if on_left else -22), y), name, font=font(24), fill="black", anchor="lm" if on_left else "rm")
            if job:
                d.line([(x + (-14 if on_left else 14), y), (x + (-80 if on_left else 80), y)], fill=c, width=5)
                d.text((x + (-90 if on_left else 90), y), job, font=font(26), fill="black",
                       anchor="rm" if on_left else "lm")
    d.text((750, 930), "17 matrix pins, none shared", font=font(24), fill="black", anchor="mm")
    return im


def option1():
    panels = [
        ("Now: shared rows. The right half's rows cross the lid in a channel to the left half.",
         still("current_wiring_all", WIDTH - 80)),
        ("Option 1: each half has its own rows. Nothing crosses and the lid channel is gone.",
         still("rows_wiring_all", WIDTH - 80)),
        ("Option 1 pins: 17 for the matrix, the screen and touchpad bus moves to A5 and D2.",
         pins_picture().resize((1100, round(1000 * 1100 / 1500)), Image.LANCZOS)),
    ]
    sheet("Option 1: rows on each half",
          "Left half on the left header, right half on the right header. Wires drawn from above, boards hidden.",
          panels).save(RENDERS / "option1_separate_rows.png")


def crop(im, margin=30, threshold=40):
    """Cut a still down to what is drawn, ignoring the faint floor grid."""
    from PIL import ImageChops
    diff = ImageChops.difference(im, Image.new("RGB", im.size, BACK)).convert("L")
    box = diff.point(lambda v: 255 if v > threshold else 0).getbbox()
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - margin), max(0, y0 - margin), min(im.width, x1 + margin),
                    min(im.height, y1 + margin)))


def pair(left, right, captions, width=740):
    """Two stills side by side at the same scale, each with its caption underneath."""
    imgs = [crop(still(n, 2000)) for n in (left, right)]
    scale = width / max(i.width for i in imgs)
    imgs = [i.resize((round(i.width * scale), round(i.height * scale)), Image.LANCZOS) for i in imgs]
    height = max(i.height for i in imgs) + 80
    out = Image.new("RGB", (WIDTH - 80, height), BACK)
    d = ImageDraw.Draw(out)
    for k, (img, cap) in enumerate(zip(imgs, captions)):
        x = k * (width + 40)
        out.paste(img, (x + (width - img.width) // 2, (height - 80 - img.height) // 2))
        d.text((x + width // 2, height - 40), cap, font=font(24), fill=INK, anchor="mm")
    return out


def option2():
    panels = [
        ("Outside, from the front", pair(
            "current_side", "cells_side",
            ["Now: keycap tops 35.5 mm above the desk", "Two 18650: 45.4 mm (+9.9 mm)"])),
        ("Inside, from the front: the stack under the plates", pair(
            "current_inside_side", "cells_inside_side",
            ["Now: pouch 9 mm, tray not needed", "Two 18650: cells 18.6 mm, tray 19.8 mm"])),
        ("Inside, from above: the bay", pair(
            "current_inside_top", "cells_inside_top",
            ["Now: pouch 20 x 40 mm", "Two 18650: tray 41 x 68 mm"])),
    ]
    sheet("Option 2: two 18650 cells",
          "Same keyboard with a taller battery bay. Everything above it is rebuilt from the model, so the case rises.",
          panels).save(RENDERS / "option2_18650.png")


if __name__ == "__main__":
    option1()
    option2()
