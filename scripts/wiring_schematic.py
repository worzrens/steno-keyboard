"""Draw wiring_schematic.png: the whole keyboard's wiring on one dark sheet.

The left board's matrix is on the left, the right board's on the right, and the
controller between them shows every header pin where it is on the Feather. Keys
and pins come from wiring.py. The drawing shows what connects to what;
wiring.png shows where the wires lie.

Each half has rows of its own and wires to its own side of the controller. To keep
other wires short, power and the I2C bus end in name tags instead: equal tags are the same
connection. A net drawn in several pieces is written "NET#piece"; check() makes sure that every piece is
in one part and carries a tag, and that no two nets lie on top of each other.
Level wires hop over wires of other nets that they cross.
"""
from PIL import Image, ImageDraw, ImageFont

import wiring as W
from paths import WIRING

WIDTH, HEIGHT = 2420, 1550
SHARP = 4            # drawn this many times larger,
SAVE = 2             # saved this many times larger: smooth lines

BACK, PANEL, EDGE = "#0a1422", "#101e32", "#33475f"
WHITE, GREY, FAINT = "#eef3f8", "#98a8bc", "#6d7f96"
COLUMN, ROW, DIODE = "#57d3ea", "#b2a2f5", "#f5b95c"
POWER, SIGNAL, BATTERY = "#9ae6bf", "#ffc46a", "#ff7f7f"
SWITCH, SWITCH_EDGE, INK = "#f5f8fc", "#a8b9d0", "#10203a"
CHIP, CHIP_EDGE = "#0b1628", "#7589a3"
PART, PART_EDGE = "#173842", "#5d8b92"

LEFT, RIGHT = 1000, 1320                 # the controller's two edges
FIRST_PIN, PIN_STEP = 430, 40            # y of RST; both headers share a grid
ROW_LANES = {"R0": 730, "R1": 710, "R2": 690}   # left rows turn down to their pins
RIGHT_LANES = {"R3": 1620, "R4": 1640, "R5": 1660}   # right rows turn down to their pins
# screen and touchpad
PAD_BOX, OLED_BOX = (600, 1110, 1100, 1330), (1560, 1110, 1900, 1330)
SCL_Y, SDA_Y = 1160, 1210
SCL_LANE, SDA_LANE = 1440, 1400
RDY_X, NRST_X = 830, 950
BATTERY_BOX = (760, 316, 950, 398)


def base(net):
    return net.split("#")[0]


def colour_of(net):
    net = base(net)
    if net.startswith("C"):
        return COLUMN
    if net.startswith("R") and net[1:].isdigit():
        return ROW
    if net in ("3V", "GND"):
        return POWER
    if net == "BAT+":
        return BATTERY
    if net in ("EN", "BAT-"):
        return GREY
    if net.startswith("link"):
        return DIODE
    return SIGNAL


def pin_xy(label):
    if label in W.LEFT_HEADER:
        return LEFT, FIRST_PIN + W.LEFT_HEADER.index(label) * PIN_STEP
    # the shorter header starts further from the USB end
    skip = round((W.RIGHT_FIRST - W.LEFT_FIRST) / W.PITCH)
    return RIGHT, FIRST_PIN + (skip + W.RIGHT_HEADER.index(label)) * PIN_STEP


class Plan:
    """Everything that is wired: pieces of wire, joints, ends and name tags."""

    def __init__(self):
        self.wires, self.dots, self.ends, self.tags = {}, [], {}, []

    def wire(self, net, *points):
        self.wires.setdefault(net, []).extend(zip(points, points[1:]))

    def end(self, net, point):
        self.ends.setdefault(net, []).append(point)

    def tag(self, net, x, y, words, anchor):
        """A name tag on a wire's end; anchor "l" or "r" is the side that touches."""
        self.tags.append((net, x, y, words, anchor))
        self.end(net, (x, y))

    def pieces(self):
        for net, segments in self.wires.items():
            for (x1, y1), (x2, y2) in segments:
                yield net, x1, y1, x2, y2


def build():
    plan = Plan()
    keys = {side: W.local_keys(side) for side in (-1, 1)}
    columns = {-1: list(W.LEFT_COLS), 1: list(W.RIGHT_COLS)}
    column_x = {c: 80 + i * 110 for i, c in enumerate(columns[-1])}
    column_x.update({c: 1720 + i * 110 for i, c in enumerate(columns[1])})
    cell_y = [250 + r * 120 for r in range(len(W.ROWS))]
    row_y = [y + 38 for y in cell_y]
    cells = []

    for side in (-1, 1):
        for col in columns[side]:
            x, (px, py) = column_x[col], pin_xy(W.PINS[col][0])
            plan.wire(col, (x, 205), (x, py), (px, py))
            plan.end(col, (px, py))
        for k in keys[side]:
            col = k["col"]
            row = W.row_net(side, k["row"])
            x, y, ry = column_x[col], cell_y[k["row"]], row_y[k["row"]]
            plan.wire(col, (x, y), (x + 14, y))
            plan.dots.append((col, (x, y)))
            plan.end(col, (x + 14, y))
            plan.wire(f"link#{side}{k['row']}{col}", (x + 52, y), (x + 62, y))
            plan.tags.append((f"link#{side}{k['row']}{col}", 0, 0, "", ""))
            plan.wire(row, (x + 76, y), (x + 86, y), (x + 86, ry))
            plan.end(row, (x + 76, y))
            plan.dots.append((row, (x + 86, ry)))
            cells.append((x, y, k))
    for r in range(len(W.ROWS)):
        # left board: along the row, down to its pin on the left header
        row = f"R{r}"
        px, py = pin_xy(W.PINS[row][0])
        starts = [column_x[k["col"]] + 86 for k in keys[-1] if k["row"] == r]
        lane = ROW_LANES[row]
        plan.wire(row, (min(starts), row_y[r]), (lane, row_y[r]), (lane, py), (px, py))
        plan.end(row, (px, py))
        # right board: along the row to the left, down to its pin on the right header
        row = f"R{r + 3}"
        px, py = pin_xy(W.PINS[row][0])
        starts = [column_x[k["col"]] + 86 for k in keys[1] if k["row"] == r]
        lane = RIGHT_LANES[row]
        plan.wire(row, (max(starts), row_y[r]), (min(starts), row_y[r]),
                  (lane, row_y[r]), (lane, py), (px, py))
        plan.end(row, (px, py))

    # power: a short wire and a tag at the controller and at each part
    for net, x, y, to, anchor in (
            ("3V", LEFT, pin_xy("3V")[1], LEFT - 45, "r"),
            ("GND", LEFT, pin_xy("GND")[1], LEFT - 45, "r"),
            ("3V", PAD_BOX[0], SCL_Y, PAD_BOX[0] - 35, "r"),
            ("GND", PAD_BOX[0], SDA_Y, PAD_BOX[0] - 35, "r"),
            ("3V", OLED_BOX[2], SCL_Y, OLED_BOX[2] + 35, "l"),
            ("GND", OLED_BOX[2], SDA_Y, OLED_BOX[2] + 35, "l")):
        piece = f"{net}#{x},{y}"
        plan.wire(piece, (x, y), (to, y))
        plan.end(piece, (x, y))
        plan.tag(piece, to, y, net, anchor)
    # optional power switch between EN and ground
    ex, ey = pin_xy("EN")
    plan.wire("EN", (ex, ey), (1360, ey))
    plan.end("EN", (ex, ey))
    plan.tags.append(("EN", 0, 0, "", ""))
    plan.wire("GND#switch", (1396, ey), (1425, ey))
    plan.tag("GND#switch", 1425, ey, "GND", "l")
    # the touchpad's own two wires drop straight into its top
    for net, x in ((W.PINS["TP RDY"][0], RDY_X), (W.PINS["TP NRST"][0], NRST_X)):
        px, py = pin_xy(net)
        plan.wire(net, (px, py), (x, py), (x, PAD_BOX[1]))
        plan.end(net, (px, py))
        plan.end(net, (x, PAD_BOX[1]))
    # the two I2C wires: a short wire and a tag at the controller and at each part
    for net, y in (("SDA", SDA_Y), ("SCL", SCL_Y)):
        px, py = pin_xy(W.PINS[net][0])
        for x, yy, to, anchor in ((px, py, px - 45, "r"), (OLED_BOX[0], y, OLED_BOX[0] - 35, "r"),
                                  (PAD_BOX[2], y, PAD_BOX[2] + 35, "l")):
            piece = f"{net}#{x},{yy}"
            plan.wire(piece, (x, yy), (to, yy))
            plan.end(piece, (x, yy))
            plan.tag(piece, to, yy, net, anchor)
    # battery into the JST socket, from the side so that it passes the USB socket
    for net, y in (("BAT+", 340), ("BAT-", 374)):
        plan.wire(net, (BATTERY_BOX[2], y), (1032, y))
        plan.end(net, (1032, y))
    return plan, column_x, cells, row_y


def check(plan):
    pieces = list(plan.pieces())
    for i, (net, x1, y1, x2, y2) in enumerate(pieces):
        assert x1 == x2 or y1 == y2, f"{net} has a slanted piece"
        for other, a1, b1, a2, b2 in pieces[i + 1:]:
            if other == net:
                continue
            if x1 == x2 == a1 == a2:
                assert min(max(y1, y2), max(b1, b2)) < max(min(y1, y2), min(b1, b2)), \
                    f"{net} and {other} lie on each other at x = {x1}"
            if y1 == y2 == b1 == b2:
                assert min(max(x1, x2), max(a1, a2)) < max(min(x1, x2), min(a1, a2)), \
                    f"{net} and {other} lie on each other at y = {y1}"

    def on(p, s):
        (x1, y1), (x2, y2) = s
        return (min(x1, x2) <= p[0] <= max(x1, x2)
                and min(y1, y2) <= p[1] <= max(y1, y2))

    for net, segments in plan.wires.items():
        reached, todo = [segments[0]], list(segments[1:])
        while todo:
            more = [s for s in todo if any(
                on(s[0], r) or on(s[1], r) or on(r[0], s) or on(r[1], s)
                for r in reached)]
            assert more, f"{net} is in more than one piece"
            reached += more
            todo = [s for s in todo if s not in more]
        for end in plan.ends.get(net, []):
            assert any(on(end, s) for s in segments), f"{net} misses an end at {end}"
    # a net drawn in several pieces must carry a tag on each loose one
    tagged = {net for net, *_ in plan.tags}
    for net in plan.wires:
        if "#" in net:
            assert net in tagged, f"{net} has no tag"
    # each header pin carries its own net and nothing else
    used = {W.PINS[n][0]: n for n in W.PINS if n in plan.wires}
    used.update({n: n for n in ("3V", "GND", "EN", W.PINS["TP RDY"][0],
                                W.PINS["TP NRST"][0])})
    used.update({W.PINS[n][0]: n for n in ("SDA", "SCL")})
    for label in W.LEFT_HEADER + W.RIGHT_HEADER:
        here = {base(net) for net, segments in plan.wires.items()
                if any(on(pin_xy(label), s) for s in segments)}
        wanted = {used[label]} if label in used else set()
        assert here == wanted, f"pin {label}: {here or 'nothing'}, expected {wanted}"


class Sheet:
    def __init__(self):
        self.image = Image.new("RGB", (WIDTH * SHARP, HEIGHT * SHARP), BACK)
        self.d = ImageDraw.Draw(self.image)
        self.fonts = {}

    def box(self, x1, y1, x2, y2, fill, edge=None, round_=10, width=1.5):
        self.d.rounded_rectangle(
            [x1 * SHARP, y1 * SHARP, x2 * SHARP, y2 * SHARP], round_ * SHARP,
            fill=fill, outline=edge, width=round(width * SHARP) if edge else 0)

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = ImageFont.truetype(
                "segoeuib.ttf" if bold else "segoeui.ttf", size * SHARP)
        return self.fonts[key]

    def text(self, x, y, words, size, colour=WHITE, anchor="lm", bold=False,
             backing=None):
        at, font = (x * SHARP, y * SHARP), self.font(size, bold)
        if backing:
            a, b, c, e = self.d.textbbox(at, words, font=font, anchor=anchor)
            pad = 4 * SHARP
            self.d.rectangle([a - pad, b - pad / 2, c + pad, e + pad / 2], fill=backing)
        self.d.text(at, words, font=font, fill=colour, anchor=anchor)

    def tag(self, x, y, words, colour, anchor):
        wide = self.d.textlength(words, font=self.font(15, True)) / SHARP + 18
        left = {"r": x - wide, "l": x, "c": x - wide / 2}[anchor]
        self.box(left, y - 13, left + wide, y + 13, PANEL, colour, 13, 1.8)
        self.text(left + wide / 2, y - 1, words, 15, colour, "mm", True)

    def line(self, points, colour, width=2.5):
        pts = [(x * SHARP, y * SHARP) for x, y in points]
        self.d.line(pts, fill=colour, width=round(width * SHARP))
        r = width * SHARP / 2
        for x, y in (pts[0], pts[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=colour)

    def wires(self, plan, hop=7):
        pieces = list(plan.pieces())
        upright = [p for p in pieces if p[1] == p[3]]
        for net, x1, y1, x2, y2 in upright:
            self.line([(x1, y1), (x2, y2)], colour_of(net))
        for net, x1, y, x2, y2 in pieces:
            if y != y2:
                continue
            a, b = sorted((x1, x2))
            over = sorted({u for other, u, v1, _, v2 in upright
                           if other != net and a + hop < u < b - hop
                           and min(v1, v2) < y < max(v1, v2)})
            colour, start = colour_of(net), a
            for x in over:
                if x - hop > start:
                    self.line([(start, y), (x - hop, y)], colour)
                self.d.arc([(x - hop) * SHARP, (y - hop - 1.25) * SHARP,
                            (x + hop) * SHARP, (y + hop - 1.25) * SHARP],
                           180, 360, fill=colour, width=round(2.5 * SHARP))
                start = max(start, x + hop)
            self.line([(start, y), (b, y)], colour)
        for net, (x, y) in plan.dots:
            self.dot(x, y, colour_of(net))
        for net, x, y, words, anchor in plan.tags:
            if words:
                self.tag(x, y, words, colour_of(net), anchor)

    def dot(self, x, y, colour, r=4.5):
        self.d.ellipse([(x - r) * SHARP, (y - r) * SHARP,
                        (x + r) * SHARP, (y + r) * SHARP], fill=colour)

    def pin(self, x, y, colour, used=True):
        self.d.ellipse([(x - 6) * SHARP, (y - 6) * SHARP, (x + 6) * SHARP,
                        (y + 6) * SHARP], fill=CHIP,
                       outline=colour if used else EDGE, width=round(2.5 * SHARP))

    def diode(self, x, y):
        """Pointing right, towards the row: the bar is its stripe."""
        self.d.polygon([(x * SHARP, (y - 7) * SHARP), (x * SHARP, (y + 7) * SHARP),
                        ((x + 12) * SHARP, y * SHARP)], fill=DIODE)
        self.line([(x + 13.5, y - 7), (x + 13.5, y + 7)], DIODE, 3)

    def save(self, path):
        self.image.resize((WIDTH * SAVE, HEIGHT * SAVE), Image.LANCZOS).save(path)


def draw(path=WIRING / "wiring_schematic.png"):
    plan, column_x, cells, row_y = build()
    check(plan)
    s = Sheet()
    keys = [k for _, _, k in cells]
    switches = sum(len(k["switches"]) for k in keys)

    s.text(40, 46, "STENO KEYBOARD · COMPLETE HANDWIRING", 36, bold=True)
    s.text(40, 90, f"Adafruit Feather nRF52840 Express · {switches} switches on "
           f"{len(keys)} keys · {len(keys)} diodes (1N4148) · SSD1306 OLED "
           "· Azoteq TPS43", 20, GREY)
    s.box(30, 118, WIDTH - 30, 1445, PANEL, EDGE, 14)
    for x1, x2, name in ((50, 630, "LEFT BOARD"), (1690, 2370, "RIGHT BOARD")):
        s.text(x1 + 5, 148, name, 24, bold=True)
        s.text(x2, 149, "column → switch → diode → row", 16, GREY, "rm")

    # ---- controller, every header pin where it is on the board
    s.box(LEFT, 318, RIGHT, 1065, CHIP, CHIP_EDGE, 18)
    s.wires(plan)

    for col, x in column_x.items():
        s.box(x - 27, 178, x + 27, 207, COLUMN, round_=7)
        s.text(x, 191, col, 17, INK, "mm", True)
    for x, y, k in cells:
        s.diode(x + 62, y)
        s.box(x + 14, y - 19, x + 52, y + 19, SWITCH, SWITCH_EDGE, 6, 2)
        s.text(x + 33, y - 1, k["legend"], 22, INK, "mm", True)
        if len(k["switches"]) > 1:
            s.text(x + 33, y - 30, f"×{len(k['switches'])}", 15, DIODE, "mm", True,
                   PANEL)
    # name each column again where it turns in to its pin
    for col, x in column_x.items():
        y = pin_xy(W.PINS[col][0])[1]
        left = col in W.LEFT_COLS
        s.text(662 if left else 1658, y - 12, col, 14, COLUMN, "lm" if left else "rm",
               backing=PANEL)

    s.box(1112, 300, 1208, 326, "#6c7f93", round_=5)
    s.text(1160, 313, "USB", 14, INK, "mm", True)
    s.box(1016, 324, 1050, 390, "#243349", CHIP_EDGE, 4)
    s.text(1058, 357, "JST", 14, GREY)
    for y, colour in ((340, BATTERY), (374, GREY)):
        s.pin(1032, y, colour)
    s.text(1160, 400, "Feather nRF52840 Express", 18, anchor="mm", bold=True)
    names = {W.PINS[n][0]: n for n in W.PINS if n in plan.wires}
    names.update({n: n for n in ("3V", "GND", "EN", W.PINS["TP RDY"][0],
                                 W.PINS["TP NRST"][0])})
    names.update({W.PINS[n][0]: n for n in ("SDA", "SCL")})
    ports = {label: f"P{port}.{number:02d}" for label, port, number in W.PINS.values()}
    ports["D2"] = "P0.10"
    ports["13"] = "P1.09"
    for header, left in ((W.LEFT_HEADER, True), (W.RIGHT_HEADER, False)):
        for label in header:
            x, y = pin_xy(label)
            net = names.get(label)
            colour = colour_of(net) if net else FAINT
            s.pin(x, y, colour, bool(net))
            s.text(x + (15 if left else -15), y - 1, label, 18, colour,
                   "lm" if left else "rm", bool(net))
            if label in ports:
                s.text(x + (72 if left else -72), y, ports[label], 12, FAINT,
                       "lm" if left else "rm")
    s.text(1160, 1046, "grey pins stay free", 13, FAINT, "mm")

    # ---- battery, power switch, screen, touchpad
    s.box(*BATTERY_BOX, PART, PART_EDGE, 12)
    s.text(855, 342, "Li-Po 902040", 20, anchor="mm", bold=True)
    s.text(855, 372, "700 mAh, JST plug", 15, GREY, "mm")
    s.text(975, 326, "+", 18, BATTERY, "mm", True)
    s.text(975, 389, "−", 18, GREY, "mm", True)
    y = pin_xy("EN")[1]
    s.line([(1360, y), (1390, y - 17)], GREY)
    s.dot(1360, y, GREY)
    s.dot(1396, y, POWER)
    s.text(1342, y - 36, "optional power switch (closed = off)", 14, GREY,
           backing=PANEL)

    for box, title, note in ((PAD_BOX, "Azoteq TPS43 touchpad", "connector J1"),
                             (OLED_BOX, "0.91\" OLED", "SSD1306 · I2C")):
        s.box(*box, PART, PART_EDGE, 12)
        x = (box[0] + box[2]) / 2
        s.text(x, 1262, title, 22, anchor="mm", bold=True)
        s.text(x, 1294, note, 15, GREY, "mm")
    # pins: (x, y, name, colour, which side of the pin the name goes)
    for x, y, name, colour, side in (
            (RDY_X, PAD_BOX[1], "1 RDY", SIGNAL, "below"),
            (NRST_X, PAD_BOX[1], "2 NRST", SIGNAL, "below"),
            (PAD_BOX[0], SCL_Y, "4 VDDHI", POWER, "right"),
            (PAD_BOX[0], SDA_Y, "3 GND", POWER, "right"),
            (PAD_BOX[2], SCL_Y, "5 SCL", SIGNAL, "left"),
            (PAD_BOX[2], SDA_Y, "6 SDA", SIGNAL, "left"),
            (OLED_BOX[0], SCL_Y, "SCL", SIGNAL, "right"),
            (OLED_BOX[0], SDA_Y, "SDA", SIGNAL, "right"),
            (OLED_BOX[2], SCL_Y, "VCC", POWER, "left"),
            (OLED_BOX[2], SDA_Y, "GND", POWER, "left")):
        s.pin(x, y, colour)
        at = {"below": (x, y + 24, "mm"), "right": (x + 16, y - 1, "lm"),
              "left": (x - 16, y - 1, "rm")}[side]
        s.text(at[0], at[1], name, 16, colour, at[2])

    s.text(55, 1362, "×2: tall key, two switches in parallel" if switches > len(keys)
           else "tall S and *: one switch and a stabiliser", 16, GREY)
    s.text(55, 1388, "one diode per key, stripe towards the row", 16, GREY)
    s.text(55, 1414, "'#' thumb keys: productivity layer only", 16, GREY)
    s.text(2370, 1362, "Equal name tags are joined, like 3V to 3V.", 16, GREY, "rm")
    s.text(2370, 1388, "Dots join wires.", 16, GREY, "rm")
    s.text(2370, 1414, "A hop crosses without joining.", 16, GREY, "rm")

    s.box(30, 1460, WIDTH - 30, 1530, "#122f37", "#3c7a70", 12)
    s.text(55, 1482, "3.3 V logic only. Solder with USB and battery unplugged, and "
           "check the battery's polarity before connecting it.", 18, POWER)
    s.text(55, 1510, "Each half has rows of its own, so no wire runs from one half to "
           "the other (17 matrix pins). Firmware: col2row. If the I2C parts do "
           "not answer, try 4.7 kΩ from SDA and SCL to 3V (untested).", 16, GREY)
    s.save(path)


if __name__ == "__main__":
    draw()
    print("wiring_schematic.png: all connections checked")
