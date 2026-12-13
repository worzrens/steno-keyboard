"""Draw the wiring of the 2 x 2 test board over a view of the real model.

usage: python scripts/draw_matrix_board.py   writes wiring/wiring_matrix_test.png
"""
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

import wiring as W
from build import OPENSCAD
from paths import SCRIPTS, WIRING

if not W.LANES:
    raise SystemExit("drawn only for the one-groove-per-wire layout")

raw = Path(tempfile.mkdtemp(prefix="steno_picture_")) / "board.png"
subprocess.run([OPENSCAD, "-o", str(raw), "--render", "--imgsize=1600,1300",
                "--autocenter", "--viewall", "--projection=o", "--colorscheme=Tomorrow",
                "--camera=0,0,0,0,0,0,200", "-D", 'part="matrix_board"', "tent.scad"],
               cwd=SCRIPTS, check=True, capture_output=True)
board = Image.open(raw).convert("RGB")
bg = Image.new("RGB", board.size, board.getpixel((2, 2)))
box = ImageChops.difference(board, bg).point(lambda v: 255 if v > 6 else 0).getbbox()
board = board.crop(box)
S = 24                                      # pixels per mm
X0, DY0, X1, DY1 = W.TEST_BOX
Y0, Y1 = -DY1, -DY0                         # as printed: design y is flipped
board = board.resize((round((X1 - X0) * S), round((Y1 - Y0) * S)), Image.LANCZOS)

LEFT, TOP = 260, 160
canvas = Image.new("RGB", (board.width + LEFT + 80, board.height + TOP + 720), "white")
canvas.paste(board, (LEFT, TOP))
d = ImageDraw.Draw(canvas)
font = lambda n, bold=False: ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", n)


def px(p):              # a point in the design frame, as it shows on the print
    return LEFT + (p[0] - X0) * S, TOP + (Y1 + p[1]) * S


def solder(p):
    x, y = px(p)
    d.ellipse([x - 14, y - 14, x + 14, y + 14], fill="#f2c200", outline="black", width=3)


keys = W.test_keys()
grooves, diodes = W.test_route()
OUT = X0 - 5.5                              # where the tails end in the picture
END = X0 - 3.0                              # where the grooves end
colours = {"C6": "#1f5fd0", "C7": "#17a2c4", "R0": "#d62728", "R1": "#e8791a"}
leg = [p for _, p, _, _ in grooves
       if len(p) == 2 and any(math.dist(p[0], W.at(k["switches"][0], W.CONTACT_A)) < 0.01
                              for k in keys)]
for p in leg:
    d.line([px(p[0]), px(p[1])], fill="#8a8a8a", width=7)
for _, centre, angle, length in diodes:
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    along = lambda t: (centre[0] + c * t, centre[1] + s * t)
    d.line([px(along(-1.9)), px(along(1.9))], fill="black", width=42)
    d.line([px(along(0.85)), px(along(1.4))], fill="white", width=42)
for name, colour in colours.items():
    paths = [p for net, p, _, _ in grooves if net == name and p not in leg]
    lane = paths[-1][-1]
    paths.append([lane, (OUT, lane[1])])
    for wide, fill in ((17, "white"), (11, colour)):
        for p in paths:
            d.line([px(q) for q in p], fill=fill, width=wide, joint="curve")
    d.text(px((OUT - 0.5, lane[1])), name, font=font(28, True), fill=colour, anchor="rm")
for p in leg:
    solder(p[0])
    solder(p[1])
for col in W.TEST_COLS:
    mine = [W.at(k["switches"][0], W.CONTACT_B) for k in keys if k["col"] == col]
    for p in mine:
        solder(p)
    first = min(mine, key=lambda p: p[1])
    # the free end of each column wire
    d.text(px((first[0], first[1] - 2.4)), f"{col} starts", font=font(26, True),
           fill=colours[col], anchor="mm", stroke_width=4, stroke_fill="white")
for p, _, _, back, ahead in W.dips(grooves):
    if back >= 0 and ahead >= 0:
        x, y = px(p)
        d.ellipse([x - 26, y - 26, x + 26, y + 26], outline="black", width=5)

d.text((40, 24), "2 x 2 matrix test: pockets up", font=font(48, True), fill="black")
d.text((40, 90), "Same way up as in the slicer. Yellow = solder joint, "
       "black = diode (white stripe).", font=font(30), fill="#333333")
y = TOP + board.height + 50
for text in (
        "1. Press all four sockets in, then solder on the board.",
        "2. Four diodes: plain leg to its contact, stripe towards the row groove.",
        "3. C6, C7 first: bare end on the contact marked 'starts', open the insulation",
        "    at the next contact and solder, then on along its own lane.",
        "4. R0, R1 next: bare end on the far diode, open the insulation at the near",
        "    diode, solder, then on along its own lane.",
        "    Ring: the C6 groove is deeper there, so that R0 lies flat over it.",
        "5. Full load: lay offcuts in the five empty lanes (other wires of this half).",
        "",
        "Test, multimeter in diode mode: red on a column tail, black on a row tail.",
        "About 0.6 V only while the key at that column and row is pressed.",
        "All four pairs, also with several keys held."):
    d.text((50, y), text, font=font(31, text.startswith("Test")), fill="black")
    y += 48
canvas.save(WIRING / "wiring_matrix_test.png")
print("wiring_matrix_test.png")
