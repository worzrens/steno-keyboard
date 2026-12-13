"""Draw the wiring of the one-key test board over a view of the real model.

usage: python scripts/draw_test_board.py   writes wiring/wiring_test_board.png
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

import wiring as W
from build import OPENSCAD
from paths import SCRIPTS, WIRING

if not W.LANES:
    raise SystemExit("drawn only for the one-socket test board (MX with stabilisers)")

raw = Path(tempfile.mkdtemp(prefix="steno_picture_")) / "board.png"
subprocess.run([OPENSCAD, "-o", str(raw), "--render", "--imgsize=1600,1100",
                "--autocenter", "--viewall", "--projection=o", "--colorscheme=Tomorrow",
                "--camera=0,0,0,0,0,0,200", "-D", 'part="coupon_board"', "tent.scad"],
               cwd=SCRIPTS, check=True, capture_output=True)
board = Image.open(raw).convert("RGB")
bg = Image.new("RGB", board.size, board.getpixel((2, 2)))
box = ImageChops.difference(board, bg).point(lambda v: 255 if v > 6 else 0).getbbox()
board = board.crop(box)
S = 24                                      # pixels per mm
X0, X1, Y0, Y1 = -13.0, 53.0, -18.0, 24.0   # the board, as printed
board = board.resize((round((X1 - X0) * S), round((Y1 - Y0) * S)), Image.LANCZOS)

LEFT, TOP = 140, 250
canvas = Image.new("RGB", (board.width + LEFT + 270, board.height + TOP + 760), "white")
canvas.paste(board, (LEFT, TOP))
d = ImageDraw.Draw(canvas)
font = lambda n, bold=False: ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", n)


def px(x, y):           # millimetres as printed (design y is flipped by the print)
    return LEFT + (x - X0) * S, TOP + (Y1 - y) * S


def line(points, colour, width=14):
    pts = [px(*p) for p in points]
    d.line(pts, fill="white", width=width + 6, joint="curve")
    d.line(pts, fill=colour, width=width, joint="curve")


def solder(x, y):
    cx, cy = px(x, y)
    d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill="#f2c200", outline="black", width=3)


def tag(x, y, number, colour):
    cx, cy = px(x, y)
    d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=colour, outline="white", width=4)
    d.text((cx, cy), str(number), font=font(36, True), fill="white", anchor="mm")


grooves, diodes = W.coupon_grooves()
flip = lambda p: (p[0], -p[1])
column, diode_run, row = ([flip(q) for q in g] for g in grooves)
RED, BLUE = "#d62728", "#1f5fd0"
anode, cathode = diode_run
line([anode, cathode], "#8a8a8a", 7)
dx, dy, angle, length = diodes[0]
cx, cy = dx, -dy
ux, uy = cathode[0] - anode[0], cathode[1] - anode[1]
n = (ux * ux + uy * uy) ** 0.5
ux, uy = ux / n, uy / n
along = lambda t: (cx + ux * t, cy + uy * t)
d.line([px(*along(-1.9)), px(*along(1.9))], fill="black", width=44)
d.line([px(*along(0.85)), px(*along(1.4))], fill="white", width=44)
line(column[:-1] + [(56.0, column[-1][1])], BLUE)
line(row[:-1] + [(56.0, row[-1][1])], RED)
for p in (anode, column[0], cathode):
    solder(*p)
d.text(px(56.6, row[-1][1]), "ROW", font=font(28, True), fill=RED, anchor="lm")
d.text(px(56.6, column[-1][1]), "COLUMN", font=font(28, True), fill=BLUE,
       anchor="lm")
tag(30.0, 4.5, 1, "#b8860b")
tag(cx + 4.0, cy, 2, "black")
tag(45.0, column[-1][1] - 2.4, 3, BLUE)
tag(45.0, row[-1][1] + 3.0, 4, RED)
for text, (x, y) in (("A", (anode[0] + 3.4, anode[1])),
                     ("B", (column[0][0] - 3.4, column[0][1]))):
    d.text(px(x, y), text, font=font(40, True), fill="black", anchor="mm",
           stroke_width=4, stroke_fill="white")

d.text((40, 24), "MX test board: pockets up, one socket",
       font=font(48, True), fill="black")
d.text((40, 90), "Yellow dots = solder joints. Same way up as in your slicer view.",
       font=font(32), fill="#333333")
y = TOP + board.height + 170
steps = [
    ("#b8860b", "1", "Press the hotswap socket into its pocket, metal contacts showing."),
    ("black", "2", "Diode in the pocket beside A. Plain leg to A, striped end away from it."),
    (BLUE, "3", "Column wire, about 60 mm: bared end on B, then along its groove to the tail."),
    (RED, "4", "Row wire, about 60 mm: bared end joined to the diode's striped leg."),
]
for colour, number, text in steps:
    d.ellipse([50, y - 4, 102, y + 48], fill=colour)
    d.text((76, y + 22), number, font=font(32, True), fill="white", anchor="mm")
    d.text((124, y + 22), text, font=font(31), fill="black", anchor="lm")
    y += 72
y += 20
for text in ("Test with a switch in the socket, multimeter in diode mode:",
             "red probe on COLUMN, black on ROW: about 0.6 V while it is pressed.",
             "Not pressed, or probes swapped: open."):
    d.text((50, y), text, font=font(32, text.startswith("Test")), fill="black")
    y += 48
canvas.save(WIRING / "wiring_test_board.png")
print(canvas.size)
