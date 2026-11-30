"""Hand wiring: the matrix, the controller pins and the wire grooves.

Every key sits where a row and a column of its matrix cross. The path of
each wire is worked out per half, in that half's own straight frame (the '*'
column at 0, y away from you), where keys form a grid. tent.py turns the paths
into grooves in the underside of the socket boards.

    switch contact B -> column wire -> controller pin
    switch contact A -> diode -> row wire -> controller pin   (stripe to the row)

usage: python wiring.py    checks the paths and draws wiring.png
"""
import math

import layout as L
from switches import S

# ---- matrix -----------------------------------------------------------------
# (row, column) of every key, by half and legend
ROWS = ("R0 top", "R1 middle", "R2 thumbs")
LEFT_COLS = ("C0", "C1", "C2", "C3", "C4")
RIGHT_COLS = ("C5", "C6", "C7", "C8", "C9", "C10")
LEFT_MATRIX = {            # [finger or thumb position in LEFT order] -> row, column
    "S0": (1, 0), "T0": (0, 1), "K1": (1, 1), "P0": (0, 2), "W1": (1, 2),
    "H0": (0, 3), "R1": (1, 3), "*0": (1, 4), "#2": (2, 2), "A2": (2, 3),
    "O2": (2, 4),
}
RIGHT_MATRIX = {
    "*0": (1, 0), "F0": (0, 1), "R1": (1, 1), "P0": (0, 2), "B1": (1, 2),
    "L0": (0, 3), "G1": (1, 3), "T0": (0, 4), "S1": (1, 4), "D0": (0, 5),
    "Z1": (1, 5), "E2": (2, 0), "U2": (2, 1), "#2": (2, 2),
}

# ---- controller: Adafruit Feather nRF52840 Express ---------------------------
# (silk label, nRF port, pin). Mapping from Zephyr's feather_connector.dtsi,
# header positions from Adafruit's board file (same Feather outline).
LEFT_HEADER = ["RST", "3V", "AREF", "GND", "A0", "A1", "A2", "A3", "A4", "A5",
               "SCK", "MO", "MI", "RX", "TX", "D2"]
RIGHT_HEADER = ["BAT", "EN", "USB", "13", "12", "11", "10", "9", "6", "5",
                "SCL", "SDA"]
LEFT_FIRST, RIGHT_FIRST = 6.35, 16.51   # first pin from the USB end of the board
PITCH = 2.54
HEADER_X = 10.16                        # each header from the middle of the board
PINS = {"R0": ("A0", 0, 4), "R1": ("A1", 0, 5), "R2": ("A2", 0, 30),
        # outer columns to the pins furthest from the USB end, so none cross
        "C0": ("MI", 0, 15), "C1": ("MO", 0, 13), "C2": ("SCK", 0, 14),
        "C3": ("A5", 0, 3), "C4": ("A4", 0, 2),
        "TP RDY": ("RX", 0, 24), "TP NRST": ("TX", 0, 25),
        "C5": ("12", 0, 8), "C6": ("11", 0, 6), "C7": ("10", 0, 27),
        "C8": ("9", 0, 26), "C9": ("6", 0, 7), "C10": ("5", 1, 8),
        "SDA": ("SDA", 0, 12), "SCL": ("SCL", 0, 11)}

# ---- grooves, mm -------------------------------------------------------------
WIRE_OD = 0.8            # 30 AWG in silicone insulation
GROOVE = 1.2             # width of a groove for one wire
DEPTH = 1.8              # two wires cross inside it
DUCT = 5.6               # the shared way to the controller
DUCT_Y = S["duct_y"]
DIODE = (2.2, 2.2)       # pocket for a 1N4148: width, depth
DIODE_RADIUS = 1.0       # of its body
# the values that depend on the switch are explained in switches.py
CONTACT_A, CONTACT_B = S["contact_a"], S["contact_b"]
ROW_AT, THUMB_ROW_AT = S["row_at"], S["thumb_row_at"]
KEY_SLANT, PAIR_SLANT = S["key_slant"], S["pair_slant"]
RISER, CORRIDOR = S["riser"], S["corridor"]
EXIT = {-1: 20.0, 1: -20.0}      # the duct runs out past the inner board edge


def local_keys(side):
    """Keys of one half in its own frame: name, switch centres, column, row."""
    columns, thumbs, matrix = (
        (L.LEFT, L.LEFT_THUMBS, LEFT_MATRIX) if side < 0 else
        (L.RIGHT, L.RIGHT_THUMBS, RIGHT_MATRIX))
    inner = len(L.LEFT) - 1 if side < 0 else 0
    names = LEFT_COLS if side < 0 else RIGHT_COLS
    half = L.PITCH / 2
    out = []

    def add(legend, tag, x, switches, kind):
        row, col = matrix[legend + tag]
        out.append({"legend": legend, "x": x, "switches": switches, "kind": kind,
                    "row": row, "col": names[col]})

    for i, column in enumerate(columns):
        x = (i - inner) * L.PITCH
        if len(column) == 1:
            add(column[0], "0", x, [(x, half), (x, -half)], "pair")
        else:
            add(column[0], "0", x, [(x, half)], "key")
            add(column[1], "1", x, [(x, -half)], "key")
    for legend, col in thumbs:
        x = (col - inner) * L.PITCH
        add(legend, "2", x, [(x, -half - L.THUMB_DROP)], "thumb")
    return out


def at(switch, offset):
    return (switch[0] + offset[0], switch[1] + offset[1])


def jumper(high, low):
    """The wire joining the A contacts of a tall key, past the lower peg."""
    top, bottom = at(high, CONTACT_A), at(low, CONTACT_A)
    bend = S["jumper_bend"]
    if not bend:
        return [top, bottom]
    x = top[0] - bend
    return [top, (x, low[1] + 3.0), (x, low[1] - 2.0), bottom]


def route(side):
    """Grooves of one half: (net, points, width, depth) and diode pockets."""
    keys = local_keys(side)
    grooves, diodes = [], []

    def groove(net, points, width=GROOVE, depth=DEPTH):
        grooves.append((net, points, width, depth))

    def diode(net, start, end, margin=(1.5, 0.4)):
        """A diode along start -> end: its body lies in a pocket on the way."""
        run = math.dist(start, end)
        ux, uy = (end[0] - start[0]) / run, (end[1] - start[1]) / run
        first, last = margin[0], run - margin[1]
        middle = (first + last) / 2
        length = min(last - first, 4.8)
        diodes.append((net, (start[0] + ux * middle, start[1] + uy * middle),
                       math.degrees(math.atan2(uy, ux)), length))
        groove(net, [start, end])

    rows = {0: L.PITCH / 2 + ROW_AT, 1: -L.PITCH / 2 + ROW_AT,
            2: -L.PITCH / 2 - L.THUMB_DROP + THUMB_ROW_AT}
    row_ends = {r: [] for r in rows}
    column_x = {}

    for k in keys:
        net = f"{k['legend']}"
        if k["kind"] in ("key", "pair"):
            low = min(k["switches"], key=lambda s: s[1])
            start = at(low, CONTACT_A)
            slant = PAIR_SLANT if k["kind"] == "pair" else KEY_SLANT
            end = (start[0] + slant, rows[k["row"]])
            diode(f"R{k['row']}", start, end)
            row_ends[k["row"]].append(end[0])
            if k["kind"] == "pair":
                high = max(k["switches"], key=lambda s: s[1])
                groove(f"pair {k['legend']}", jumper(high, low))
            x = k["x"] + CONTACT_B[0]
            top = max(s[1] for s in k["switches"]) + CONTACT_B[1]
            bottom = min(s[1] for s in k["switches"]) + CONTACT_B[1]
            ys = column_x.setdefault(k["col"], [x, top, bottom])
            ys[1], ys[2] = max(ys[1], top), min(ys[2], bottom)

    for k in keys:
        if k["kind"] == "thumb":
            (s,) = k["switches"]
            start = at(s, CONTACT_A)
            end = (start[0] + S["thumb_slant"], rows[2])
            diode("R2", start, end)
            row_ends[2].append(end[0])
            x, _, bottom = column_x[k["col"]]
            xt = s[0] + CONTACT_B[0]
            turn, joined = S["thumb_turn"][side]
            groove(k["col"], [(x, bottom), (x, turn), (xt, joined),
                              (xt, s[1] + CONTACT_B[1])])

    # columns: one straight groove through the sockets, crossing the duct
    for col, (x, top, bottom) in column_x.items():
        groove(col, [(x, top), (x, bottom)] if top != bottom else
               [(x, top), (x, DUCT_Y)])
        if top < DUCT_Y:
            groove(col, [(x, top), (x, DUCT_Y)])

    riser = RISER[side]

    # rows: straight under the keys to the riser, then up or down into the duct
    for r in (0, 1):
        xs = row_ends[r] + [riser]
        groove(f"R{r}", [(min(xs), rows[r]), (max(xs), rows[r])])
    xs = row_ends[2] + [CORRIDOR[side]]
    groove("R2", [(min(xs), rows[2]), (max(xs), rows[2])])
    groove("R2", [(CORRIDOR[side], rows[2]), (CORRIDOR[side], -31.0),
                  (riser, -23.0)])
    groove("rows", [(riser, rows[0]), (riser, DUCT_Y)])
    groove("rows", [(riser, -23.0), (riser, DUCT_Y)])

    outer = min(c[0] for c in column_x.values()) if side < 0 else \
        max(c[0] for c in column_x.values())
    groove("duct", [(outer, DUCT_Y), (EXIT[side], DUCT_Y)], DUCT)
    return grooves, diodes


def to_plate(side, point):
    return L.turn(*point, side * L.HALF_OFFSET, side * L.ANGLE)


def plate_grooves():
    """For tent.py: grooves and diode pockets in plate coordinates."""
    grooves, diodes = [], []
    for side in (-1, 1):
        g, d = route(side)
        grooves += [(side, net, [to_plate(side, p) for p in points], width, depth)
                    for net, points, width, depth in g]
        diodes += [(side, *to_plate(side, centre), angle + side * L.ANGLE, length)
                   for _, centre, angle, length in d]
    return grooves, diodes


def boxes():
    """Rectangles covering every groove and diode pocket, in plate coordinates."""
    grooves, diodes = plate_grooves()
    out = []
    for _, _, points, width, _ in grooves:
        for a, b in zip(points, points[1:]):
            out.append(L.rect((a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                              math.dist(a, b) + width, width,
                              math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
    out += [L.rect(x, y, length, DIODE[0], angle)
            for _, x, y, angle, length in diodes]
    return out


# the same for the two-switch key of the test coupon, whose switches are at
# x = 30, y = +/-9.5
def coupon_grooves():
    x, low, high = 30.0, (30.0, -L.PITCH / 2), (30.0, L.PITCH / 2)
    start = at(low, CONTACT_A)
    end = (start[0] + PAIR_SLANT, low[1] + ROW_AT)
    grooves = [[at(high, CONTACT_B), at(low, CONTACT_B)],
               jumper(high, low), [start, end],
               [end, (x + 21.0, end[1])]]
    run = math.dist(start, end)
    middle = (1.5 + run - 0.4) / 2 / run
    diode = (start[0] + (end[0] - start[0]) * middle,
             start[1] + (end[1] - start[1]) * middle,
             math.degrees(math.atan2(end[1] - start[1], end[0] - start[0])),
             min(run - 1.9, 4.8))
    return grooves, [diode]


def write_scad(path="wiring_data.scad"):
    grooves, diodes = plate_grooves()

    def points(items):
        return "[" + ", ".join("[%.3f, %.3f]" % p for p in items) + "]"

    with open(path, "w", encoding="utf-8") as f:
        f.write("// Generated by tent.py from wiring.py.\n")
        f.write(f"groove_depth = {DEPTH};\ndiode_pocket = [{DIODE[0]}, {DIODE[1]}];"
                "  // width, depth\n")
        f.write("// [half, width, points] in plate coordinates\n")
        f.write("grooves = [" + ",\n  ".join(
            f"[{side}, {width}, {points(p)}]  /* {net} */"
            for side, net, p, width, _ in grooves) + "];\n")
        f.write("// [half, x, y, angle, length]\n")
        f.write("diodes = [" + ",\n  ".join(
            "[%d, %.3f, %.3f, %.3f, %.3f]" % d for d in diodes) + "];\n")
        g, d = coupon_grooves()
        f.write("coupon_grooves = [" + ", ".join(points(p) for p in g) + "];\n")
        f.write("coupon_diodes = [" + ", ".join(
            "[%.3f, %.3f, %.3f, %.3f]" % item for item in d) + "];\n")


def segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n)) if n else 0.0
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def check(side):
    """Distances that matter, in the half's own frame. Returns a list of faults."""
    keys = local_keys(side)
    grooves, diodes = route(side)
    segments = [(net, a, b, w) for net, pts, w, _ in grooves
                for a, b in zip(pts, pts[1:])]
    faults = []
    # holes that go through the board, and the lid pillar under each switch
    round_things = []
    for k in keys:
        for s in k["switches"]:
            round_things.append(("centre hole", s, S["centre_d"] / 2))
            round_things += [("peg hole", at(s, (dx, 0.0)), S["peg_d"] / 2)
                             for dx in (-S["peg_x"], S["peg_x"])]
            round_things.append(("pillar", at(s, S["pillar_at"]), 1.9))
    for what, centre, radius in round_things:
        for net, a, b, w in segments:
            gap = segment_distance(centre, a, b) - radius - w / 2
            if gap < 0.15:
                faults.append(f"{net} is {gap:.2f} from a {what} at "
                              f"({centre[0]:.1f}, {centre[1]:.1f})")
    # nothing may run across a diode body
    for net, centre, angle, length in diodes:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        body = [(centre[0] + c * t, centre[1] + s * t)
                for t in [length * (i / 8 - 0.5) * 0.8 for i in range(9)]]
        for other, a, b, w in segments:
            if other == net or other.startswith("pair"):
                continue
            if min(segment_distance(p, a, b) for p in body) < w / 2 + 0.5:
                faults.append(f"{other} runs over a diode of {net} at "
                              f"({centre[0]:.1f}, {centre[1]:.1f})")
    # a diode's body must lie beside the sockets, not on one
    def clear_of(p, outline):
        sides = list(zip(outline, outline[1:] + outline[:1]))
        inside = sum((a[1] > p[1]) != (b[1] > p[1]) and
                     p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                     for a, b in sides) % 2
        return 0.0 if inside else min(segment_distance(p, a, b) for a, b in sides)

    for net, centre, angle, length in diodes:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        body = [(centre[0] + c * t, centre[1] + s * t)
                for t in [length * (i / 8 - 0.5) * 0.8 for i in range(9)]]
        gap = min(clear_of(p, [at(q, point) for point in S["socket_body"]])
                  for k in keys for q in k["switches"] for p in body)
        if gap < DIODE_RADIUS:
            faults.append(f"a diode of {net} at ({centre[0]:.1f}, {centre[1]:.1f}) "
                          f"is {gap:.2f} from a socket's middle line")
    # each net's grooves form one piece that holds all its joints and reaches
    # the duct
    def crosses(a, b, c, d):
        def turn(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0

    def touches(a, b):
        return (any(segment_distance(p, *s) < 0.1 for one, two in ((a, b), (b, a))
                    for p in one for s in zip(two, two[1:]))
                or any(crosses(*one, *two) for one in zip(a, a[1:])
                       for two in zip(b, b[1:])))

    joints = {}
    for k in keys:
        row, col = f"R{k['row']}", k["col"]
        joints.setdefault(col, []).extend(at(s, CONTACT_B) for s in k["switches"])
        low = min(k["switches"], key=lambda s: s[1])
        joints.setdefault(row, []).append(at(low, CONTACT_A))
        if k["kind"] == "pair":
            high = max(k["switches"], key=lambda s: s[1])
            for end in (at(high, CONTACT_A), at(low, CONTACT_A)):
                if not any(net.startswith("pair") and end in pts
                           for net, pts, _, _ in grooves):
                    faults.append(f"{k['legend']}: jumper does not reach a contact")
    for net, points in joints.items():
        mine = [pts for n, pts, _, _ in grooves
                if n == net or n == "duct" or (n == "rows" and net[0] == "R")]
        reached = [next(pts for n, pts, _, _ in grooves if n == "duct")]
        while True:
            more = [m for m in mine if m not in reached
                    and any(touches(m, r) for r in reached)]
            if not more:
                break
            reached += more
        for q in points:
            if not any(segment_distance(q, *seg) < 0.1 for pts in reached
                       for seg in zip(pts, pts[1:])):
                faults.append(f"{net} does not reach its joint at "
                              f"({q[0]:.1f}, {q[1]:.1f})")
    # every key is on one crossing, and no crossing is used twice
    used = [(k["row"], k["col"]) for k in keys]
    if len(set(used)) != len(used):
        faults.append("two keys share a row and column")
    return sorted(set(faults))


def main():
    total = 0
    for side, name in ((-1, "left"), (1, "right")):
        faults = check(side)
        keys = local_keys(side)
        total += len(faults)
        print(f"{name}: {len(keys)} inputs, {len(faults)} faults")
        for f in faults:
            print("   ", f)
    inputs = sum(len(local_keys(s)) for s in (-1, 1))
    print(f"matrix {len(ROWS)} x {len(LEFT_COLS) + len(RIGHT_COLS)}, "
          f"{inputs} inputs, {len(ROWS) + len(LEFT_COLS) + len(RIGHT_COLS)} pins")
    return total


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
