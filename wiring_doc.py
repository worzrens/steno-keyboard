"""Draw the wiring pictures and write WIRING.md from wiring.py."""
import math

from PIL import Image, ImageDraw, ImageFont

import layout as L
import wiring as W
import wiring_schematic

COLOURS = {"R0": "#d62728", "R1": "#ff7f0e", "R2": "#b5179e", "R3": "#8c564b",
           "C0": "#1f77b4", "C1": "#2ca02c", "C2": "#17becf", "C3": "#6a3d9a",
           "C4": "#0b6e4f", "C5": "#1f77b4", "C6": "#2ca02c", "C7": "#17becf",
           "C8": "#6a3d9a", "C9": "#0b6e4f", "C10": "#7f7f00"}
PAIR = "#555555"
SLACK = 25.0                       # spare wire at the controller end


def font(size):
    return ImageFont.truetype("arial.ttf", size)


def wires(side):
    """One path per controller wire (and per jumper), in the half's own frame."""
    grooves, _ = W.route(side)
    keys = W.local_keys(side)
    columns = sorted({k["col"] for k in keys}, key=lambda c: int(c[1:]))
    nets = ["R0", "R1", "R2"] + columns
    lane = {n: -6.9 + i * 4.6 / (len(nets) - 1) for i, n in enumerate(nets)}
    riser = W.RISER[side]
    out = {n: [] for n in nets}
    for net, points, _, _ in grooves:
        if net in out:
            out[net].append(points)
        elif net.startswith("pair"):
            out.setdefault("pair", []).append(points)
    starts = {"R0": L.PITCH / 2 + W.ROW_AT, "R1": -L.PITCH / 2 + W.ROW_AT,
              "R2": -23.0}
    for i, row in enumerate(("R0", "R1", "R2")):
        x = riser + (i - 1) * 0.35
        out[row].append([(riser, starts[row]), (x, starts[row]), (x, lane[row]),
                         (W.EXIT[side], lane[row])])
    for col in columns:
        x = next(k["x"] for k in keys if k["col"] == col
                 and k["kind"] in ("key", "pair")) + W.CONTACT_B[0]
        out[col].append([(x, lane[col]), (W.EXIT[side], lane[col])])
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
        _, diodes = W.route(side)
        x0, x1 = (-92, 32) if side < 0 else (-32, 108)
        y0, y1 = -55, 18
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
               "band = its stripe. Grey = jumper between two sockets.",
               font=font(24), fill="#333333")
        for k in keys:
            for s in k["switches"]:
                square(s, 14, outline="#bbbbbb", width=2)
                for name, offset in (("A", W.CONTACT_A), ("B", W.CONTACT_B)):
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
        ex = px((W.EXIT[side] - (6 if side < 0 else -6), -9.5))
        d.text(ex, "to controller", font=font(22), fill="black", anchor="mm")
        panels.append(im)
    width = max(p.width for p in panels)
    canvas = Image.new("RGB", (width, sum(p.height + 30 for p in panels)), "white")
    y = 0
    for p in panels:
        canvas.paste(p, (0, y))
        y += p.height + 30
    canvas.save("wiring.png")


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
             "SDA": "OLED SDA, touchpad 6", "SCL": "OLED SCL, touchpad 5",
             "RX": "touchpad 1 (RDY)", "TX": "touchpad 2 (NRST)",
             "EN": "optional power switch to GND"}
    rows = {"A0": "R0 (both boards)", "A1": "R1 (both boards)",
            "A2": "R2 (both boards)"}
    scale = 900 / 50.8
    for header, first, x, anchor in ((W.LEFT_HEADER, W.LEFT_FIRST, 590, "r"),
                                     (W.RIGHT_HEADER, W.RIGHT_FIRST, 910, "l")):
        for i, label in enumerate(header):
            y = 90 + (first + i * W.PITCH) * scale
            net = used.get(label)
            text = rows.get(label) or extra.get(label) or (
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
    im.save("wiring_pins.png")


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
             "Generated by `python wiring_doc.py` from `wiring.py`; edit that file, "
             "not this one.", "",
             "![Whole keyboard](wiring_schematic.png)", "",
             "![Boards from underneath](wiring.png)", "",
             "![Controller pins](wiring_pins.png)", "",
             "## How it works", "",
             "A 3 x 11 matrix on 14 pins. Each of the 25 keys joins one column to one",
             "row through one diode:", "",
             "```", "column pin -> contact B | switch | contact A -> diode |>| -> row pin",
             "```", "",
             "- The diode's stripe points to the row wire.",
             "- Tall `S` and `*`: both switches are in parallel (jumper A to A, the "
             "column", "  wire joins B to B) and share one diode.",
             "- In firmware: `col2row`.", "",
             "## Matrix", "",
             "| | " + " | ".join(columns) + " |",
             "|---" * (len(columns) + 1) + "|"]
    for r, name in enumerate(W.ROWS):
        lines.append(f"| **{name}** | " + " | ".join(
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
              "| TPS43 touchpad (J1) | 1 RDY | RX |", "| | 2 NRST | TX |",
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
              "| 5 m | [30 AWG silicone wire, 0.8 mm outside]"
              "(https://arduino.ua/prod8095-kabel-30awg-v-silikonovii-izolyacii-50-sm-chornii), "
              "several colours |",
              "| 1 | 6-way cable or adapter for the touchpad's connector |", "",
              "## Grooves", "",
              f"- Wire grooves: {W.GROOVE} mm wide, {W.DEPTH} mm deep, enough for two "
              "wires to cross.",
              f"- Diode pockets: {W.DIODE[0]} x {W.DIODE[1]} mm.",
              f"- Duct to the controller: {W.DUCT} mm wide. Each board has one exit, "
              "beside the Feather.", "",
              "## Order of work", "",
              "1. Wire one board at a time, before it goes into the case. Press all its",
              "   sockets in first.",
              "2. Diodes: bend one leg to the contact A, lay the body in its pocket,",
              "   stripe towards the row groove. Solder the contact.",
              "3. Jumpers of the tall keys.",
              "4. Column wires: strip a few mm where they touch each contact B. Leave the",
              "   free end long and lay it in the duct to the exit.",
              "5. Row wires: strip where each diode's striped leg meets the groove, solder,",
              "   and run them back through the riser and duct.",
              "6. Label each tail, then test every key with a multimeter in diode mode:",
              "   red probe on the column tail, black on the row tail. It reads about",
              "   0.6 V only while that key is pressed.",
              "7. Fit the boards, then solder the tails to the Feather. The three row wires",
              "   of the right board cross under the Feather to the left pins.",
              "8. Solder quickly (about 2 s per joint): the printed board softens.", "",
              "## ZMK pins", "", "```dts", "kscan0: kscan {",
              '    compatible = "zmk,kscan-gpio-matrix";',
              '    diode-direction = "col2row";', "    col-gpios"]
    for i, net in enumerate(columns):
        _, port, pin = W.PINS[net]
        lines.append(f"        {'=' if i == 0 else ','} <&gpio{port} {pin} "
                     f"GPIO_ACTIVE_HIGH>   // {net}")
    lines += ["        ;", "    row-gpios"]
    for i in range(len(W.ROWS)):
        _, port, pin = W.PINS[f"R{i}"]
        lines.append(f"        {'=' if i == 0 else ','} <&gpio{port} {pin} "
                     f"(GPIO_ACTIVE_HIGH | GPIO_PULL_DOWN)>   // R{i}")
    lines += ["        ;", "};", "```", "",
              "Pin numbers are from Zephyr's `feather_connector.dtsi`. The key map and",
              "matrix transform are not written yet.", "",
              "## Not verified", "",
              "- Nothing has been wired. Groove fit with real wire and diodes: try the",
              "  test board first.",
              "- The touchpad's connector pitch, and whether it needs its own I2C pull-up",
              "  resistors (4.7 k to 3V) if the bus does not answer.",
              "- Room under the Feather for the three crossing wires (about 1 mm).", ""]
    with open("WIRING.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    wiring_schematic.draw()
    board_drawing()
    pin_drawing()
    document()
    print("wiring_schematic.png, wiring.png, wiring_pins.png, WIRING.md")
