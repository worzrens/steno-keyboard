"""Draw the wiring pictures and write WIRING.md from wiring.py."""
import math

from PIL import Image, ImageDraw, ImageFont

import layout as L
from switches import S
import wiring as W
import wiring_schematic
from paths import WIRING

COLOURS = {"R0": "#d62728", "R1": "#ff7f0e", "R2": "#b5179e", "R3": "#d62728",
           "R4": "#ff7f0e", "R5": "#b5179e",
           "C0": "#1f77b4", "C1": "#2ca02c", "C2": "#17becf", "C3": "#6a3d9a",
           "C4": "#0b6e4f", "C5": "#1f77b4", "C6": "#2ca02c", "C7": "#17becf",
           "C8": "#6a3d9a", "C9": "#0b6e4f", "C10": "#7f7f00"}
PAIR = "#555555"
SLACK = 25.0                       # spare wire at the controller end
PAIRED = S["tall"] == "pair"       # tall keys sit on two switches


def font(size):
    return ImageFont.truetype("arial.ttf", size)


def wires(side):
    """One path per controller wire (and per jumper), in the half's own frame."""
    grooves, _ = W.route(side)
    if W.LANES:                 # each wire simply follows its own grooves
        keys = W.local_keys(side)
        columns = sorted({k["col"] for k in keys}, key=lambda c: int(c[1:]))
        return {n: [p for net, p, _, _ in grooves if net == n]
                for n in [W.row_net(side, r) for r in range(3)] + columns}
    keys = W.local_keys(side)
    columns = sorted({k["col"] for k in keys}, key=lambda c: int(c[1:]))
    nets = ["R0", "R1", "R2"] + columns
    foot = W.RISER[side]
    out = {n: [] for n in nets}
    join = {}                       # where each wire enters the duct
    for net, points, _, _ in grooves:
        if net.startswith("pair"):
            out.setdefault("pair", []).append(points)
        elif net in columns and points[-1][1] == W.DUCT_Y:
            join[net] = points[-1][0]
            out[net].insert(0, points)
        elif net in out:
            out[net].append(points)
    around = S["rows_round"].get(side)
    for row in ("R0", "R1", "R2"):
        join[row] = around[3] if around else foot
    # Lanes across the duct: the further from the exit a wire enters, the
    # further back it lies, so that none has to cross another in the duct.
    order = sorted(nets, key=lambda n: (-abs(join[n] - W.EXIT[side]), n))
    spread = W.DUCT - 1.0
    lane = {n: W.DUCT_Y + spread / 2 - i * spread / (len(order) - 1)
            for i, n in enumerate(order)}
    for col in columns:
        first = out[col][0]
        out[col][0] = first[:-1] + [(first[-1][0], lane[col])]
        out[col].append([(join[col], lane[col]), (W.EXIT[side], lane[col])])
    starts = {"R0": L.PITCH / 2 + W.ROW_AT, "R1": -L.PITCH / 2 + W.ROW_AT,
              "R2": -23.0}
    for i, row in enumerate(("R0", "R1", "R2")):
        shift = side * (1 - i) * 0.35
        path = [(foot, starts[row]), (foot + shift, starts[row])]
        if around:
            under, x, bend, _ = around
            path += [(foot + shift, under + (1 - i) * 0.6),
                     (x + shift, under + (1 - i) * 0.6), (x + shift, bend)]
        path += [(join[row] + shift, lane[row]), (W.EXIT[side], lane[row])]
        out[row].append(path)
    return out


def pin_position(net, board_top):
    label = W.PINS[net][0]
    if label in W.LEFT_HEADER:
        i = W.LEFT_HEADER.index(label)
        return -W.HEADER_X, board_top - W.LEFT_FIRST - i * W.PITCH
    i = W.RIGHT_HEADER.index(label)
    return W.HEADER_X, board_top - W.RIGHT_FIRST - i * W.PITCH


def lengths():
    """Length of each controller wire, rounded up to 5 mm."""
    keys = L.keys_at(L.HALF_OFFSET)
    _, board = L.case_outline(L.HALF_OFFSET, keys)
    board_top = max(y for _, y in board)
    out = {}
    for side in (-1, 1):
        for net, paths in wires(side).items():
            if net == "pair":
                continue
            run = sum(math.dist(a, b) for p in paths for a, b in zip(p, p[1:]))
            end = W.to_plate(side, paths[-1][-1])
            run += math.dist(end, pin_position(net, board_top)) + SLACK
            out[(side, net)] = 5 * math.ceil(run / 5)
    return out


def board_drawing():
    scale = 12
    panels = []
    for side, title in ((-1, "LEFT board"), (1, "RIGHT board")):
        keys = W.local_keys(side)
        grooves, diodes = W.route(side)
        x0, x1 = (-92, 32) if side < 0 else (-32, 108)
        y0, y1 = -55, 22
        im = Image.new("RGB", ((x1 - x0) * scale, (y1 - y0) * scale + 120), "white")
        d = ImageDraw.Draw(im)

        def px(p):          # seen from underneath, bar side at the bottom
            return (p[0] - x0) * scale, 120 + (p[1] - y0) * scale

        def square(centre, size, **style):
            a, b = px((centre[0] - size / 2, centre[1] - size / 2))
            c, e = px((centre[0] + size / 2, centre[1] + size / 2))
            d.rectangle([a, b, c, e], **style)

        d.text((20, 14), f"{title}: underside, as it lies after printing",
               font=font(36), fill="black")
        d.text((20, 62), "Back edge at the bottom. Thick black = diode, white "
               "band = its stripe." + (" Grey = jumper between two sockets."
                                       if PAIRED else ""),
               font=font(24), fill="#333333")
        d.text((20, 94), "Ring = the column groove is deeper there: lay columns "
               "before rows.", font=font(24), fill="#333333")
        for k in keys:
            for s in k["switches"]:
                square(s, 14, outline="#bbbbbb", width=2)
                for name, offset in zip("AB", W.contacts(k)):
                    c = W.at(s, offset)
                    square(c, 2.7, fill="#e0c068", outline="black")
                    d.text(px((c[0], c[1] - 2.4)), name, font=font(20), fill="black",
                           anchor="mm")
                d.text(px((s[0] - 1.5, s[1] + 3.2)), k["legend"], font=font(54),
                       fill="black", anchor="mm")
        for net, paths in wires(side).items():
            for p in paths:
                d.line([px(q) for q in p], fill=COLOURS.get(net, PAIR),
                       width=3 if p[-1][0] == W.EXIT[side] else 6, joint="curve")
        for p, _, _, back, ahead in W.dips(grooves):
            if back >= 0 and ahead >= 0:        # one ring for each dip
                x, y = px(p)
                d.ellipse([x - 13, y - 13, x + 13, y + 13], outline="black", width=3)
        for net, centre, angle, length in diodes:
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            along = lambda t: (centre[0] + c * t, centre[1] + s * t)
            d.line([px(along(-length / 2)), px(along(length / 2))], fill="black",
                   width=20)
            d.line([px(along(length / 2 - 1.2)), px(along(length / 2 - 0.7))],
                   fill="white", width=20)
        # legend of the wires leaving the board
        nets = [n for n in wires(side) if n != "pair"]
        # the empty corner beside the thumb keys
        bx, by = px((-88, -48) if side < 0 else (62, -48))
        d.text((bx, by - 34), "wire -> controller pin", font=font(24), fill="black")
        for i, net in enumerate(nets):
            col, row = i % 2, i // 2
            step = (190, 34)
            X, Y = bx + col * step[0], by + row * step[1]
            d.line([(X, Y + 12), (X + 36, Y + 12)], fill=COLOURS[net], width=8)
            d.text((X + 44, Y), f"{net} -> {W.PINS[net][0]}", font=font(24),
                   fill="black")
        for y in ((20.8, -9.0) if W.LANES else (W.DUCT_Y + 5.0,)):
            ex = px((W.EXIT[side] - (6 if side < 0 else -6), y))
            d.text(ex, "to controller", font=font(22), fill="black", anchor="mm")
        panels.append(im)
    width = max(p.width for p in panels)
    canvas = Image.new("RGB", (width, sum(p.height + 30 for p in panels)), "white")
    y = 0
    for p in panels:
        canvas.paste(p, (0, y))
        y += p.height + 30
    canvas.save(WIRING / "wiring.png")


def pin_drawing():
    W_, H = 1500, 1040
    im = Image.new("RGB", (W_, H), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 20), "Feather from the top, USB end up (as it sits in the case)",
           font=font(34), fill="black")
    d.rectangle([560, 90, 940, 990], outline="black", width=4, fill="#eef2f5")
    d.rectangle([700, 74, 800, 140], outline="black", width=3, fill="#bbbbbb")
    d.text((750, 170), "USB", font=font(26), fill="black", anchor="mm")
    used = {}
    for net, (label, _, _) in W.PINS.items():
        used[label] = net
    extra = {"3V": "OLED VCC, touchpad 4", "GND": "OLED GND, touchpad 3",
             W.PINS["SDA"][0]: "I2C SDA: OLED, touchpad 6",
             W.PINS["SCL"][0]: "I2C SCL: OLED, touchpad 5",
             W.PINS["TP RDY"][0]: "touchpad 1 (RDY)",
             W.PINS["TP NRST"][0]: "touchpad 2 (NRST)",
             "EN": "optional power switch to GND"}
    rows = {W.PINS[f"R{r}"][0]: f"R{r} ({'left' if r < 3 else 'right'} board)"
            for r in range(6)}
    scale = 900 / 50.8
    for header, first, x, anchor in ((W.LEFT_HEADER, W.LEFT_FIRST, 590, "r"),
                                     (W.RIGHT_HEADER, W.RIGHT_FIRST, 910, "l")):
        for i, label in enumerate(header):
            y = 90 + (first + i * W.PITCH) * scale
            net = used.get(label)
            text = extra.get(label) or rows.get(label) or (
                f"{net} ({'left' if int(net[1:]) < 5 else 'right'} board)"
                if net else "")
            colour = COLOURS.get(net, "#222222" if text else "#bbbbbb")
            d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=colour, outline="black")
            left = anchor == "r"
            d.text((x + (22 if left else -22), y), label, font=font(24), fill="black",
                   anchor="lm" if left else "rm")
            if text:
                d.line([(x + (-14 if left else 14), y),
                        (x + (-80 if left else 80), y)], fill=colour, width=5)
                d.text((x + (-90 if left else 90), y), text, font=font(26),
                       fill="black", anchor="rm" if left else "lm")
    d.text((750, 930), "battery: JST socket", font=font(22), fill="black", anchor="mm")
    im.save(WIRING / "wiring_pins.png")


def block_rows():
    """For each plug-in block, its wires in pin order from the USB end: (pin, net, mm)."""
    long = lengths()
    owner = {label: net for net, (label, _, _) in W.PINS.items()}
    out = []
    for header, labels in W.BLOCKS:
        rows = []
        for label in labels:
            net = owner[label]
            side = -1 if net in W.LEFT_COLS or net in ("R0", "R1", "R2") else 1
            rows.append((label, net, long[(side, net)]))
        out.append((header, rows))
    return out


def soldering_drawing():
    """wiring_soldering.png: each plug-in block as it is made on the bench."""
    blocks = block_rows()
    width, slot, top = 2050, 58, 250
    height = top + max(len(r) for _, r in blocks) * slot + 330
    im = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 20), "Plug-in blocks: make each one on the bench", font=font(40), fill="black")
    for i, line in enumerate((
            "Solder the wires to a 2.54 mm female header (or crimp Dupont housings), in the order shown.",
            "Top = the USB end. Strip 2 mm, tin, 2 s on each joint. Label every wire at both ends.",
            "Lengths include 25 mm spare. Then plug the block onto the Feather's header pins.")):
        d.text((30, 80 + i * 36), line, font=font(26), fill="#333333")
    col = 640
    for n, (header, rows) in enumerate(blocks):
        x0 = n * col + 60
        names = {(-1, 5): "left columns", (-1, 3): "left rows", (1, 9): "right cols + rows"}
        title = f"{len(rows)}-way, {'left' if header < 0 else 'right'} header: " + names.get(
            (header, len(rows)), "")
        d.text((x0, top - 60), title, font=font(28), fill="black")
        d.rectangle([x0, top - 6, x0 + 330, top + len(rows) * slot + 6], fill="#2a2a2c",
                    outline="black", width=3)
        for k, (pin, net, mm) in enumerate(rows):
            y = top + k * slot + slot // 2
            d.ellipse([x0 + 12, y - 11, x0 + 34, y + 11], fill="#c8a251", outline="black")
            d.text((x0 + 48, y), f"pin {pin}", font=font(24), fill="white", anchor="lm")
            d.line([(x0 + 330, y), (x0 + 395, y)], fill=COLOURS.get(net, "#222222"), width=10)
            d.text((x0 + 410, y), f"{net}  {mm} mm", font=font(26), fill="black", anchor="lm")
    y = top + max(len(r) for _, r in blocks) * slot + 50
    for i, line in enumerate((
            "Per wire: the length is what leaves the board edge for the block, plus the slack.",
            "Do all wires of one block together, from the same spool length, so the order stays.",
            "Test with a multimeter in diode mode before plugging in: a block's wire must read",
            "about 0.6 V only while its key is pressed (column wire red, row wire black).",
            "Power, the touchpad and the screen: Dupont leads to 3V, GND, SCK, MO, A5, D2 (loose pins).")):
        d.text((30, y + i * 38), line, font=font(26), fill="#333333")
    im.save(WIRING / "wiring_soldering.png")


def document():
    long = lengths()
    keys = {s: W.local_keys(s) for s in (-1, 1)}
    cell = {}
    for side, ks in keys.items():
        for k in ks:
            cell[(k["row"], k["col"])] = (
                f"{'left' if side < 0 else 'right'} {k['legend']}")
    columns = list(W.LEFT_COLS) + list(W.RIGHT_COLS)
    lines = ["# Wiring", "",
             "Generated by `python scripts/wiring_doc.py` from `scripts/wiring.py`; "
             "edit those,", "not this file.", "",
             "![Whole keyboard](wiring_schematic.png)", "",
             "![Boards from underneath](wiring.png)", "",
             "![Controller pins](wiring_pins.png)", "",
             "![Plug-in blocks](wiring_soldering.png)", "",
             "## How it works", "",
             "Each half has rows of its own: 6 rows (R0-R2 left, R3-R5 right) and 11",
             "columns on 17 pins, so nothing runs from one half to the other. Each of",
             "the 25 keys joins one column to one row through one diode:", "",
             "```", "column pin -> contact B | switch | contact A -> diode |>| -> row pin",
             "```", "",
             "- The diode's stripe points to the row wire.",
             *(["- Tall `S` and `*`: both switches are in parallel (jumper A to "
                "A, the column", "  wire joins B to B) and share one diode."]
               if PAIRED else
               ["- Tall `S` and `*`: one switch each, turned the other way to the "
                "rest", "  (its socket too); the stabiliser needs no wiring."]),
             "- In firmware: `col2row`.", "",
             "## Matrix", "",
             "| | " + " | ".join(columns) + " |",
             "|---" * (len(columns) + 1) + "|"]
    for r, name in enumerate(W.ROWS):
        lines.append(f"| **R{r} / R{r + 3} {name.split(' ', 1)[1]}** | " + " | ".join(
            cell.get((r, c), "") for c in columns) + " |")
    lines += ["", "## Pins", "", "| Net | Feather pin | nRF52840 | Wires, mm |",
              "|---|---|---|---|"]
    for net, (label, port, pin) in W.PINS.items():
        runs = [f"{'left' if s < 0 else 'right'} {long[(s, net)]}" for s in (-1, 1)
                if (s, net) in long]
        lines.append(f"| {net} | {label} | P{port}.{pin:02d} | {', '.join(runs)} |")
    total = sum(long.values()) / 1000
    lines += ["", f"Lengths include {SLACK:.0f} mm spare at the controller end. The "
              f"matrix wires add up to", f"about {total:.1f} m; add the jumpers, the "
              "screen and the touchpad (buy 5 m).", "",
              "## Other connections", "",
              "| Part | Part pin | Feather |", "|---|---|---|",
              "| OLED | VCC, GND, SCL, SDA | 3V, GND, SCL, SDA |",
              f"| TPS43 touchpad (J1) | 1 RDY | {W.PINS['TP RDY'][0]} |",
              f"| | 2 NRST | {W.PINS['TP NRST'][0]} |",
              "| | 3 GND | GND |", "| | 4 VDDHI | 3V |", "| | 5 SCL | SCL |",
              "| | 6 SDA | SDA |",
              "| Battery | JST PH | battery socket (check polarity first) |",
              "| Power switch (optional) | two legs | EN and GND; closed = off |", "",
              "3V and GND each take two wires. The screen and touchpad share the I2C",
              "pins.", "",
              "## Materials", "",
              "| Qty | Part |", "|---|---|",
              "| 25 | [1N4148 diode, DO-35]"
              "(https://arduino.ua/prod4882-diod-1n4148-do-35-200ma-100v) (buy spares) |",
              "| 3 | 2.54 mm female headers or Dupont housings: 1 x 5, 1 x 3, 1 x 9 "
              "(the Feather needs male header pins on top) |",
              "| 5 m | [30 AWG silicone wire, 0.8 mm outside]"
              "(https://arduino.ua/prod8095-kabel-30awg-v-silikonovii-izolyacii-50-sm-chornii), "
              "several colours |",
              "| 1 | 6-way cable or adapter for the touchpad's connector |", "",
              "## Grooves", "",
              *([f"- A path for every wire, {W.DEPTH} mm deep: a "
                 f"{W.GROOVE} mm groove of its own, or a",
                 "  lane in a shared channel where several run side by side, kept "
                 "apart by",
                 f"  ridges {W.LANES['ridge'][0]:g} mm high."] if W.LANES else
                [f"- Wire grooves: {W.GROOVE} mm wide, {W.DEPTH} mm deep."]),
              f"- Where a row passes over a column, the column groove dips to "
              f"{W.DIP:g} mm,",
              "  so that the row wire lies flat on top.",
              f"- Diode pockets: {W.DIODE[0]} x {W.DIODE[1]} mm.",
              *(["- Each board has two exits towards the Feather: columns behind the",
                 "  top row, rows between the finger rows.", ""] if W.LANES else
                [f"- Duct to the controller: {W.DUCT} mm wide, behind the top row. "
                 "Each board",
                 "  has one exit, beside the Feather.", ""]),
              "## Order of work", "",
              "1. Wire one board at a time, out of the case. Press all its sockets in",
              "   first and solder them in place: the pockets hold them where the",
              "   switches expect them.",
              "2. Tin each contact and each bared wire, then join them in about 2 s.",
              "   The printed board softens with heat: let a joint cool before the next",
              "   one on the same socket.",
              "3. Do not cut wire to length first. Lay it in the groove from the spool,",
              "   mark it at each contact, then bare 2-3 mm there: at an end, strip it;",
              "   part way along, cut round the insulation and push it apart.",
              "4. Diodes: bend one leg to the contact A, lay the body in its pocket,",
              "   stripe towards the row groove. Solder the contact.",
              *(["5. Jumpers of the tall keys."] if PAIRED else
                ["5. The '*' diodes lead straight to the R1 lane: join each to "
                 "the R1", "   wire there."]),
              "6. Column wires first, one wire for each column: bare end on the",
              "   contact nearest you (a thumb key's where there is one),",
              "   along its path, baring 2-3 mm at each further contact, and on to",
              "   the exit. Press it to the bottom of every dip.",
              "7. Row wires next, over the columns: bare where each diode's striped",
              "   leg meets the groove, solder, and run each along its own path to",
              "   the exit." if W.LANES else "   the duct.",
              "8. Label each tail and leave 25 mm spare. Test every key with a",
              "   multimeter in diode mode: red probe on the column tail, black on the",
              "   row tail. It reads about 0.6 V only while that key is pressed.",
              "9. Fit the boards. Each group of tails plugs onto the Feather's header as",
              "   one block: left columns on A0-A4 (5-way), left rows on MI, RX, TX",
              "   (3-way), right columns on 13..6 and rows on 5, SCL, SDA (9-way). The",
              "   wires leave each board in the same order as the pins, so none cross.",
              "",
              "## Test board", "",
              "`matrix_plate` and `matrix_board` (plate 6 of the slicer project) are",
              "four keys of the right half with their real grooves"
              + (", and empty" if W.LANES else "."),
              *(["lanes for its other five wires: lay offcuts in them to try the "
                 "full load."] if W.LANES else []),
              "It takes 4 sockets, 4 switches, 4 diodes, 3 M2 x 6 screws and 4 wires",
              "of about 150 mm.", "",
              *(["![2 x 2 test board](wiring_matrix_test.png)", "",
                 "![Wired, in 3D](../renders/matrix_wired.png)", "",
                 "![Depth of each cut](../renders/matrix_depths.png)", ""]
                if W.LANES else []),
              "## ZMK pins", "", "```dts", "kscan0: kscan {",
              '    compatible = "zmk,kscan-gpio-matrix";',
              '    diode-direction = "col2row";', "    col-gpios"]
    for i, net in enumerate(columns):
        _, port, pin = W.PINS[net]
        lines.append(f"        {'=' if i == 0 else ','} <&gpio{port} {pin} "
                     f"GPIO_ACTIVE_HIGH>   // {net}")
    lines += ["        ;", "    row-gpios"]
    for i in range(W.ROW_PINS):
        _, port, pin = W.PINS[f"R{i}"]
        lines.append(f"        {'=' if i == 0 else ','} <&gpio{port} {pin} "
                     f"(GPIO_ACTIVE_HIGH | GPIO_PULL_DOWN)>   // R{i}")
    lines += ["        ;", "};", "```", "",
              "Pin numbers are from Zephyr's `feather_connector.dtsi`. The matrix transform",
              "and the key map are in [`firmware/`](../firmware/README.md), written by",
              "`scripts/firmware.py`.", "",
              "## Not verified", "",
              "- Nothing has been wired. Groove fit with real wire and diodes: try the",
              "  test board first.",
              f"- The board is only {1.6 + S['socket_t'] + 0.05 - W.DIP:.2f} mm thick "
              "under a dip.",
              *(["- Whether the low ridges print cleanly and keep the wires in "
                 "their lanes."] if W.LANES else []),
              "- The touchpad's connector pitch, and whether it needs its own I2C pull-up",
              "  resistors (4.7 k to 3V) if the bus does not answer.",
              "- SCL and SDA carry rows R4 and R5: check that the Feather has no pull-ups",
              "  on them. The I2C bus is on A5 and D2; D2 is the NFC pin, so the firmware",
              "  must set it to a normal pin (CONFIG_NFCT_PINS_AS_GPIOS).",
              "- The firmware (6 rows x 11 columns) has not been flashed to a keyboard.", ""]
    with open(WIRING / "WIRING.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    wiring_schematic.draw()
    board_drawing()
    pin_drawing()
    soldering_drawing()
    document()
    print("wiring_schematic.png, wiring.png, wiring_pins.png, wiring_soldering.png, WIRING.md")
