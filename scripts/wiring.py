"""Hand wiring: the matrix, the controller pins and the wire grooves.

Every key sits where a row and a column of its matrix cross. The path of
each wire is worked out per half, in that half's own straight frame (the '*'
column at 0, y away from you), where keys form a grid. tent.py turns the paths
into grooves in the underside of the socket boards.

    switch contact B -> column wire -> controller pin
    switch contact A -> diode -> row wire -> controller pin   (stripe to the row)

usage: python scripts/wiring.py    checks the paths
"""
import math

import layout as L
from paths import SCRIPTS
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
# Each half has rows of its own (R0-R2 left, R3-R5 right), so nothing crosses to the other
# half. Its wires leave the board in a fixed order and meet the header in the same order,
# so none cross, and each group can end in one plug-in block. The screen and touchpad bus
# sits on the left header: SDA on A5, SCL on D2 (the NFC pin, freed in firmware).
SEPARATE_ROWS = True
ROW_PINS = 6 if SEPARATE_ROWS else 3
PINS = {"R0": ("MI", 0, 15), "R1": ("RX", 0, 24), "R2": ("TX", 0, 25),
        "R3": ("5", 1, 8), "R4": ("SCL", 0, 11), "R5": ("SDA", 0, 12),
        "C0": ("A0", 0, 4), "C1": ("A1", 0, 5), "C2": ("A2", 0, 30),
        "C3": ("A3", 0, 28), "C4": ("A4", 0, 2),
        "C5": ("6", 0, 7), "C6": ("9", 0, 26), "C7": ("10", 0, 27),
        "C8": ("11", 0, 6), "C9": ("12", 0, 8), "C10": ("13", 1, 9),
        "TP RDY": ("SCK", 0, 14), "TP NRST": ("MO", 0, 13),
        "SDA": ("A5", 0, 3), "SCL": ("D2", 0, 10)}
# the plug-in blocks: the header and the pin labels each one covers
BLOCKS = [(-1, ["A0", "A1", "A2", "A3", "A4"]), (-1, ["MI", "RX", "TX"]),
          (1, ["13", "12", "11", "10", "9", "6", "5", "SCL", "SDA"])]


def row_net(side, row, plain=False):
    """The net of a row: the right half's are R3 to R5, unless a test piece."""
    return f"R{row + 3}" if SEPARATE_ROWS and side > 0 and not plain else f"R{row}"


# ---- grooves, mm -------------------------------------------------------------
WIRE_OD = 0.8            # 30 AWG in silicone insulation
GROOVE = 1.2             # width of a groove for one wire
DEPTH = 1.8
DIP = DEPTH + WIRE_OD    # a column groove's depth where a row crosses it
RAMP = 2.0               # length of the slope down to it
DUCT_Y, DUCT = S["duct_y"], S["duct_w"]  # the shared way, behind the top row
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
        if len(column) == 1 and S["tall"] == "stab":
            add(column[0], "0", x, [(x, 0.0)], "stab")
        elif len(column) == 1:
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


def contacts(key):
    """The A (diode) and B (column) contacts, from the centre of a key's switch.

    A stabilised key's switch is turned half round (layout.switch_turn).
    """
    if key["kind"] != "stab":
        return CONTACT_A, CONTACT_B
    return ((-CONTACT_A[0], -CONTACT_A[1]), (-CONTACT_B[0], -CONTACT_B[1]))


def turned(key, point):
    """A point given for a switch the usual way round, as this key has it."""
    return (-point[0], -point[1]) if key["kind"] == "stab" else point


def jumper(high, low):
    """The wire joining the A contacts of a tall key, past the lower peg."""
    top, bottom = at(high, CONTACT_A), at(low, CONTACT_A)
    bend = S["jumper_bend"]
    if not bend:
        return [top, bottom]
    x = top[0] - bend
    return [top, (x, low[1] + 3.0), (x, low[1] - 2.0), bottom]


def diode_pocket(start, end, margin=(1.5, 0.4)):
    """Pocket for a diode's body on the way start -> end: centre, angle, length."""
    run = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / run, (end[1] - start[1]) / run
    first, last = margin[0], run - margin[1]
    middle = (first + last) / 2
    return ((start[0] + ux * middle, start[1] + uy * middle),
            math.degrees(math.atan2(uy, ux)), min(last - first, 4.8))


LANES = S.get("lanes")


def route(side, keys=None, exit_x=None):
    """Grooves of one half: (net, points, width, depth) and diode pockets.

    Some of a half's keys and another end for the wires give a smaller board.
    """
    return (route_lanes if LANES else route_shared)(side, keys, exit_x)


def rounded(points, radius, step=10.0):
    """A path with its corners turned into arcs.

    `radius` is one value, or {index of a point: radius} with one value for the
    others under None. Returns the new path and, for each rounded point, where
    its arc starts and ends in it. A bend shrinks if the path is too short.
    """
    out, arcs = [points[0]], {}
    for i in range(1, len(points) - 1):
        a, b, c = out[-1], points[i], points[i + 1]
        back, ahead = math.dist(a, b), math.dist(b, c)
        r = radius.get(i, radius[None]) if isinstance(radius, dict) else radius
        if back < 1e-6 or ahead < 1e-6:
            out.append(b)
            continue
        u = ((a[0] - b[0]) / back, (a[1] - b[1]) / back)
        v = ((c[0] - b[0]) / ahead, (c[1] - b[1]) / ahead)
        turn = math.pi - math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
        if turn < math.radians(2):
            out.append(b)
            continue
        room = ahead / 2 if i + 2 < len(points) else ahead
        t = min(r * math.tan(turn / 2), back, room)
        r = t / math.tan(turn / 2)
        p, q = (b[0] + u[0] * t, b[1] + u[1] * t), (b[0] + v[0] * t, b[1] + v[1] * t)
        mid = math.hypot(u[0] + v[0], u[1] + v[1])
        reach = math.hypot(r, t) / mid
        o = (b[0] + (u[0] + v[0]) * reach, b[1] + (u[1] + v[1]) * reach)
        first = math.atan2(p[1] - o[1], p[0] - o[0])
        sweep = (math.atan2(q[1] - o[1], q[0] - o[0]) - first + math.pi) \
            % (2 * math.pi) - math.pi
        count = max(1, math.ceil(abs(sweep) / math.radians(step) - 1e-6))
        arc = [(o[0] + r * math.cos(first + sweep * j / count),
                o[1] + r * math.sin(first + sweep * j / count))
               for j in range(1, count)]
        if math.dist(out[-1], p) > 1e-6:
            out.append(p)
        arcs[i] = (len(out) - 1, len(out) + len(arc))
        out += arc + [q]
    if math.dist(out[-1], points[-1]) > 1e-6:
        out.append(points[-1])
    return out, arcs


def column_lanes(side):
    """How far back each column of a half leaves it: nearest the exit, nearest
    the keys, so that no column has to cross another."""
    join = {}
    for k in local_keys(side):
        join.setdefault(k["col"], k["x"] + contacts(k)[1][0])
    order = sorted(join, key=lambda c: abs(join[c] - EXIT[side]))
    return {c: LANES["column_first"] + i * LANES["column_pitch"]
            for i, c in enumerate(order)}


def route_lanes(side, keys=None, exit_x=None):
    """Every wire in a groove of its own, up to the edge of the board.

    Columns leave behind the top row, rows between the two finger rows.
    """
    plain = keys is not None        # a test piece keeps the plain row names
    keys = keys or local_keys(side)
    end_x = EXIT[side] if exit_x is None else exit_x
    grooves, diodes = [], []
    width = LANES["width"]

    def groove(net, points, w=GROOVE):
        grooves.append((net, points, w, DEPTH))

    def diode(net, start, end, margin=(1.5, 0.4)):
        diodes.append((net, *diode_pocket(start, end, margin)))
        groove(net, [start, end])

    rows = {0: L.PITCH / 2 + ROW_AT, 1: -L.PITCH / 2 + ROW_AT,
            2: -L.PITCH / 2 - L.THUMB_DROP + THUMB_ROW_AT}
    row_ends = {r: [] for r in rows}
    column_x = {}                   # column -> [x, its contact nearest the user]

    for k in keys:
        net = row_net(side, k['row'], plain)
        if k["kind"] == "thumb":
            continue
        s = min(k["switches"], key=lambda s: s[1])
        a, b = contacts(k)
        start = at(s, a)
        if k["kind"] == "stab" and k["legend"] == "*":
            # its diode leads straight to the row's own path
            diode(net, start, LANES["star_end"][side], LANES["star_margin"][side])
        elif k["kind"] == "stab":   # 'S': beside its socket down to its row
            end = (start[0] + S["s_diode"][0], S["s_diode"][1])
            diode(net, start, end)
            row_ends[k["row"]].append(end[0])
            s_joint = end
        else:
            inner = side > 0 and abs(k["x"] - L.PITCH) < 0.1
            end = (start[0] + (LANES["inner_slant"] if inner else KEY_SLANT),
                   rows[k["row"]])
            diode(net, start, end)
            row_ends[k["row"]].append(end[0])
        entry = column_x.setdefault(k["col"], [s[0] + b[0], s[1] + b[1]])
        entry[1] = min(entry[1], s[1] + b[1])

    bend = LANES["corner"]
    for k in keys:
        if k["kind"] == "thumb":
            (s,) = k["switches"]
            start = at(s, CONTACT_A)
            end = (start[0] + S["thumb_slant"], rows[2])
            diode(row_net(side, 2, plain), start, end)
            row_ends[2].append(end[0])
            x, bottom = column_x[k["col"]]
            xt = s[0] + CONTACT_B[0]
            turn, joined = S["thumb_turn"][side]
            if any(t["kind"] == "stab" and t["col"] == k["col"] for t in keys):
                turn, joined = S["tall_turn"]
            groove(k["col"], rounded([(x, bottom), (x, turn), (xt, joined),
                                      (xt, s[1] + CONTACT_B[1])], bend)[0])

    def path(net, points, radius, narrow_from):
        """A groove along `points`, a lane's width from corner `narrow_from` on."""
        line, arcs = rounded(points, radius)
        cut = arcs[narrow_from][1] if narrow_from in arcs else 0
        if cut:
            groove(net, line[:cut + 1])
        groove(net, line[cut:], width)

    # columns: back to a lane of their own, then along it to the exit
    lanes = column_lanes(side)
    for name, (x, bottom) in column_x.items():
        y = lanes[name]
        path(name, [(x, bottom), (x, y), (end_x, y)], bend, 1)

    # rows: under the keys, then to a lane of their own between the finger rows
    for r, ends in row_ends.items():
        if not ends:
            continue
        net, lane = row_net(side, r, plain), LANES["rows"][r]
        far = min(ends) if side < 0 else max(ends)
        if r == 0:
            down, there = LANES["r0_down"][side]
            path(net, [(far, rows[0]), (down, rows[0]), (there, lane),
                       (end_x, lane)], bend, 2)
        elif r == 1:
            there = LANES["risers"][side][0]
            run = [(far, rows[1]), (there, rows[1]), (there, lane), (end_x, lane)]
            radius = {None: LANES["top_corner"][side][0],
                      1: LANES["inner_corner"][side]}
            if side < 0:            # the row starts at the 'S' diode, above it
                if any(k["kind"] == "stab" and k["legend"] == "S" for k in keys):
                    run = [s_joint, (s_joint[0], rows[1])] + run[1:]
                    radius = {None: LANES["top_corner"][side][0], 1: bend,
                              2: LANES["inner_corner"][side]}
                    path(net, run, radius, 2)
                    continue
            path(net, run, radius, 1)
        else:
            there = LANES["risers"][side][1]
            corridor = LANES["corridor"][side]
            turn = LANES["r2_turn"][side]
            xs = ends + [corridor]
            groove(net, [(min(xs), rows[2]), (max(xs), rows[2])])
            path(net, [(far, rows[2]), (corridor, rows[2]), (corridor, -31.0),
                       (there, turn), (there, lane), (end_x, lane)],
                 {None: bend, 4: LANES["top_corner"][side][1]}, 3)
    return grooves, diodes


def ridges(grooves):
    """Where two lanes run side by side: their wall comes down to a low ridge.

    Each is (start of the ridge, midway between the lanes, its angle, its
    length, the distance between the lanes' centres).
    """
    if not LANES:
        return []
    lanes = [(net, a, b) for net, pts, w, _ in grooves if w == LANES["width"]
             for a, b in zip(pts, pts[1:]) if math.dist(a, b) > 1e-6]
    out = []
    for i, (net, a, b) in enumerate(lanes):
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        for other, c, d in lanes[i + 1:]:
            span = math.dist(c, d)
            v = ((d[0] - c[0]) / span, (d[1] - c[1]) / span)
            if other == net or abs(u[0] * v[1] - u[1] * v[0]) > 0.04:
                continue
            offset = u[0] * (c[1] - a[1]) - u[1] * (c[0] - a[0])
            if not LANES["width"] < abs(offset) < 1.5:
                continue
            along = [(p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1] for p in (c, d)]
            low, high = max(0.0, min(along)), min(length, max(along))
            if high - low < 0.2:
                continue
            start = (a[0] + u[0] * low - u[1] * offset / 2,
                     a[1] + u[1] * low + u[0] * offset / 2)
            out.append((start, math.degrees(math.atan2(u[1], u[0])), high - low,
                        abs(offset)))
    return out


def route_shared(side, keys=None, exit_x=None):
    """The wires share one duct behind the top row.

    The duct runs behind the top row, so that columns go straight into it.
    Some of a half's keys and another end of the duct give a smaller test board.
    """
    plain = keys is not None        # a test piece keeps the plain row names
    keys = keys or local_keys(side)
    grooves, diodes = [], []

    def groove(net, points, width=GROOVE, depth=DEPTH):
        grooves.append((net, points, width, depth))

    def diode(net, start, end, margin=(1.5, 0.4)):
        diodes.append((net, *diode_pocket(start, end, margin)))
        groove(net, [start, end])

    rows = {0: L.PITCH / 2 + ROW_AT, 1: -L.PITCH / 2 + ROW_AT,
            2: -L.PITCH / 2 - L.THUMB_DROP + THUMB_ROW_AT}
    row_ends = {r: [] for r in rows}
    column_x = {}                   # column -> [x, its contact nearest the user]
    joins = []                      # where things enter the duct

    def column(name, x, y):
        entry = column_x.setdefault(name, [x, y])
        entry[1] = min(entry[1], y)

    for k in keys:
        net = row_net(side, k['row'], plain)
        if k["kind"] == "stab":
            (s,) = k["switches"]
            a, b = contacts(k)
            start = at(s, a)
            if k["legend"] == "*":      # its diode leads straight into the duct
                end = (start[0] + S["star_slant"], DUCT_Y - DUCT / 2)
                diode(net, start, end, S["star_margin"])
                groove(net, [end, (end[0], DUCT_Y)])
                joins.append(end[0])
            else:                       # 'S': beside its socket down to its row
                end = (start[0] + S["s_diode"][0], S["s_diode"][1])
                diode(net, start, end)
                groove(net, [end, (end[0], rows[k["row"]])])
                row_ends[k["row"]].append(end[0])
            column(k["col"], s[0] + b[0], s[1] + b[1])
        elif k["kind"] in ("key", "pair"):
            low = min(k["switches"], key=lambda s: s[1])
            start = at(low, CONTACT_A)
            slant = PAIR_SLANT if k["kind"] == "pair" else KEY_SLANT
            end = (start[0] + slant, rows[k["row"]])
            diode(net, start, end)
            row_ends[k["row"]].append(end[0])
            if k["kind"] == "pair":
                high = max(k["switches"], key=lambda s: s[1])
                groove(f"pair {k['legend']}", jumper(high, low))
            for s in k["switches"]:
                column(k["col"], k["x"] + CONTACT_B[0], s[1] + CONTACT_B[1])

    for k in keys:
        if k["kind"] == "thumb":
            (s,) = k["switches"]
            start = at(s, CONTACT_A)
            end = (start[0] + S["thumb_slant"], rows[2])
            diode(row_net(side, 2, plain), start, end)
            row_ends[2].append(end[0])
            x, bottom = column_x[k["col"]]
            xt = s[0] + CONTACT_B[0]
            turn, joined = S["thumb_turn"][side]
            if any(t["kind"] == "stab" and t["col"] == k["col"] for t in keys):
                turn, joined = S["tall_turn"]
            groove(k["col"], [(x, bottom), (x, turn), (xt, joined),
                              (xt, s[1] + CONTACT_B[1])])

    # columns: from the contact nearest the user straight back into the duct
    for name, (x, bottom) in column_x.items():
        path = [(x, bottom), (x, DUCT_Y)]
        star = any(k["legend"] == "*" and k["col"] == name for k in keys)
        if star and side in S["star_bend"]:     # leans in, to stay on the board
            y, lean = S["star_bend"][side]
            path = [(x, bottom), (x, y), (x + lean, DUCT_Y)]
        groove(name, path)
        joins.append(path[-1][0])

    # rows: straight under the keys to the riser, then up it into the duct
    riser = RISER[side]
    for r in (0, 1):
        if row_ends[r]:
            xs = row_ends[r] + [riser]
            groove(row_net(side, r, plain), [(min(xs), rows[r]), (max(xs), rows[r])])
    low = rows[1]                   # where the riser starts
    if row_ends[2]:
        low = -23.0
        xs = row_ends[2] + [CORRIDOR[side]]
        groove(row_net(side, 2, plain), [(min(xs), rows[2]), (max(xs), rows[2])])
        groove(row_net(side, 2, plain), [(CORRIDOR[side], rows[2]), (CORRIDOR[side], -31.0),
                      (riser, low)])
    if side in S["rows_round"]:
        # the rows pass under the holes of the '*' switch and go up beyond it
        under, x, bend, top = S["rows_round"][side]
        groove("rows", [(riser, low), (riser, under)])
        groove("rows", [(riser, rows[0]), (riser, under)])
        groove("rows", [(riser, under), (x, under)], 2 * GROOVE)
        groove("rows", [(x, under), (x, bend), (top, DUCT_Y)])
    else:
        top = riser
        groove("rows", [(riser, low), (riser, DUCT_Y)])
    joins.append(top)

    outer = min(joins) if side < 0 else max(joins)
    end_x = EXIT[side] if exit_x is None else exit_x
    groove("duct", [(outer, DUCT_Y), (end_x, DUCT_Y)], DUCT)
    return grooves, diodes


def crossing(a, b, c, d):
    """Where segments a-b and c-d cross, inside both of them, or None."""
    def turn(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    one, two = turn(c, d, a), turn(c, d, b)
    if turn(a, b, c) * turn(a, b, d) < -1e-6 and one * two < -1e-6:
        f = one / (one - two)
        return a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])
    return None


def dips(grooves):
    """Where a column groove goes deeper, so that a row wire lies flat over it.

    One entry for each straight stretch of column groove that a dip reaches:
    (point, angle of the stretch, half length of the flat bottom, how far the
    stretch runs behind and ahead of the point). Near a bend the point is on
    the stretch's line continued, and one of those two lengths is negative.
    """
    rows = [(a, b, w) for net, pts, w, _ in grooves if net[0] in "Rr"
            for a, b in zip(pts, pts[1:])]
    out = []
    for net, pts, _, _ in grooves:
        if net[0] != "C":
            continue
        stretches, start = [], 0.0
        for a, b in zip(pts, pts[1:]):
            length = math.dist(a, b)
            if length:
                stretches.append((a, b, start, start + length))
                start += length
        for a, b, first, last in stretches:
            for c, d, width in rows:
                p = crossing(a, b, c, d)
                if p is None:
                    continue
                along = first + math.dist(a, p)
                across = abs(math.sin(math.atan2(d[1] - c[1], d[0] - c[0]) -
                                      math.atan2(b[1] - a[1], b[0] - a[0])))
                flat = width / 2 / max(across, 0.5) + 0.2
                reach = flat + RAMP
                for e, f, low, high in stretches:
                    if along + reach <= low or along - reach >= high:
                        continue
                    ux, uy = (f[0] - e[0]) / (high - low), (f[1] - e[1]) / (high - low)
                    centre = (e[0] + ux * (along - low), e[1] + uy * (along - low))
                    out.append((centre, math.degrees(math.atan2(uy, ux)), flat,
                                along - low, high - along))
    return out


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


# the same for the tall key of the test coupon, centred at x = 30, y = 0
def coupon_grooves():
    if S["tall"] == "stab":
        centre, key = (30.0, 0.0), {"kind": "stab"}
        a, b = (at(centre, p) for p in contacts(key))
        if LANES:
            back, margin = LANES["column_first"], LANES["star_margin"][-1]
            x, y = LANES["star_end"][-1]
            end = (centre[0] + x, y)
        else:
            back, margin = DUCT_Y, S["star_margin"]
            end = (a[0] + S["star_slant"], DUCT_Y - DUCT / 2)
        grooves = [[b, (b[0], back), (51.0, back)], [a, end],
                   [end, (51.0, end[1])]]
        if LANES:
            grooves[0] = rounded(grooves[0], LANES["corner"])[0]
        middle, angle, length = diode_pocket(a, end, margin)
        return grooves, [(*middle, angle, length)]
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


# a 2 x 2 piece of the right half, to try several wires together
TEST_COLS = ("C6", "C7")
TEST_BOX = (1.0, -24.0, 57.0, 21.5 if LANES else 19.0)  # x0, y0, x1, y1
TEST_SCREWS = [(4.5, 3.0), (4.5, -16.0), (53.0, -3.0)]


def test_keys():
    return [k for k in local_keys(1) if k["col"] in TEST_COLS and k["row"] < 2]


def test_route():
    """Its grooves and diode pockets; the wires run off the left edge.

    With a groove for each wire it also has the empty grooves of the other
    five wires of the right half, to try the full load.
    """
    end_x = TEST_BOX[0] - 3.0
    grooves, diodes = route(1, test_keys(), end_x)
    if LANES:
        lanes = column_lanes(1)
        width = LANES["width"]
        for col, y in lanes.items():
            if col not in TEST_COLS:        # in front of ours, they stop short
                start = 20.0 if y < lanes[TEST_COLS[0]] else TEST_BOX[2] - 8.0
                grooves.append(("spare", [(start, y), (end_x, y)], width, DEPTH))
        y, x = LANES["rows"][2], LANES["risers"][1][1]
        grooves.append(("spare", [(x, y), (end_x, y)], width, DEPTH))
    return grooves, diodes


def plate_dips():
    return [(side, *to_plate(side, p), angle + side * L.ANGLE, flat, back, ahead)
            for side in (-1, 1)
            for p, angle, flat, back, ahead in dips(route(side)[0])]


def plate_ridges():
    return [(side, *to_plate(side, p), angle + side * L.ANGLE, length, apart)
            for side in (-1, 1)
            for p, angle, length, apart in ridges(route(side)[0])]


def write_scad(path=SCRIPTS / "wiring_data.scad"):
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
        f.write("// the wire of each groove above\n")
        f.write("groove_nets = [" + ", ".join(
            f'"{net}"' for _, net, *_ in grooves) + "];\n")
        f.write("// [half, x, y, angle, length]\n")
        f.write("diodes = [" + ",\n  ".join(
            "[%d, %.3f, %.3f, %.3f, %.3f]" % d for d in diodes) + "];\n")
        f.write(f"dip_depth = {DIP:g};\ndip_ramp = {RAMP:g};\n")
        f.write("// column grooves deepened under rows:\n"
                "// [half, x, y, angle, flat half length, room before, room after]\n")
        f.write("dips = [" + ",\n  ".join(
            "[%d, %.3f, %.3f, %.3f, %.3f, %.3f, %.3f]" % d
            for d in plate_dips()) + "];\n")
        height, base, top = LANES["ridge"] if LANES else (0, 0, 0)
        f.write(f"ridge_size = [{height:g}, {base:g}, {top:g}];"
                "  // height, width at the floor, at the top\n")
        f.write("// low ridges between side-by-side lanes:\n"
                "// [half, x, y, angle, length, distance between the lanes]\n")
        f.write("ridges = [" + ",\n  ".join(
            "[%d, %.3f, %.3f, %.3f, %.3f, %.3f]" % r for r in plate_ridges())
            + "];\n")
        g, d = coupon_grooves()
        f.write("coupon_grooves = [" + ", ".join(points(p) for p in g) + "];\n")
        f.write("coupon_diodes = [" + ", ".join(
            "[%.3f, %.3f, %.3f, %.3f]" % item for item in d) + "];\n")
        g, d = test_route()
        f.write("// the 2 x 2 test board, in the right half's own frame\n")
        f.write(f"matrix_box = {list(TEST_BOX)};\n")
        f.write(f"matrix_screws = {points(TEST_SCREWS)};\n")
        switches = [s for k in test_keys() for s in k["switches"]]
        f.write(f"matrix_keys = {points(switches)};\n")
        f.write("matrix_grooves = [" + ",\n  ".join(
            f"[{width}, {points(p)}]  /* {net} */"
            for net, p, width, _ in g) + "];\n")
        f.write("matrix_diodes = [" + ", ".join(
            "[%.3f, %.3f, %.3f, %.3f]" % (*centre, angle, length)
            for _, centre, angle, length in d) + "];\n")
        f.write("matrix_ridges = [" + ", ".join(
            "[0, %.3f, %.3f, %.3f, %.3f, %.3f]" % (*p, angle, length, apart)
            for p, angle, length, apart in ridges(g)) + "];\n")
        f.write("matrix_dips = [" + ", ".join(
            "[0, %.3f, %.3f, %.3f, %.3f, %.3f, %.3f]" % (*p, angle, flat, back, ahead)
            for p, angle, flat, back, ahead in dips(g)) + "];\n")


def segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n)) if n else 0.0
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def shared_grooves(grooves, rib=0.25, near=3.0):
    """Places where two wires' grooves run together instead of crossing."""
    segments = [(net, a, b, w) for net, pts, w, _ in grooves
                for a, b in zip(pts, pts[1:]) if a != b]
    faults = []
    for i, (n, a, b, w) in enumerate(segments):
        for m, c, d, v in segments[i + 1:]:
            if n == m or "pair" in n + m:
                continue
            meets = [p for net, e, f, _ in segments if net == n
                     for other, g, h, _ in segments if other == m
                     if (p := crossing(e, f, g, h))]
            steps = max(2, int(math.dist(a, b) * 4))
            for j in range(steps + 1):
                p = (a[0] + (b[0] - a[0]) * j / steps,
                     a[1] + (b[1] - a[1]) * j / steps)
                if (segment_distance(p, c, d) < (w + v) / 2 + rib
                        and not any(math.dist(p, q) < near for q in meets)):
                    faults.append(f"{n} and {m} share a groove near "
                                  f"({p[0]:.1f}, {p[1]:.1f})")
                    break
    return faults


def check(side, keys=None):
    """Distances that matter, in the half's own frame. Returns a list of faults."""
    plain = keys is not None        # a test piece keeps the plain row names
    keys = keys or local_keys(side)
    grooves, diodes = route(side, keys if plain else None)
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
            round_things.append(("pillar", at(s, turned(k, S["pillar_at"])), 1.9))
    for what, centre, radius in round_things:
        for net, a, b, w in segments:
            gap = segment_distance(centre, a, b) - radius - w / 2
            if gap < 0.15:
                faults.append(f"{net} is {gap:.2f} from a {what} at "
                              f"({centre[0]:.1f}, {centre[1]:.1f})")
    # a diode pocket must miss the holes as well
    for net, centre, angle, length in diodes:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        ends = [(centre[0] + c * t, centre[1] + s * t)
                for t in (-length / 2, length / 2)]
        for what, hole, radius in round_things:
            if what != "pillar" and segment_distance(hole, *ends) < radius + DIODE[0] / 2:
                faults.append(f"a diode pocket of {net} cuts a {what} at "
                              f"({hole[0]:.1f}, {hole[1]:.1f})")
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
        gap = min(clear_of(p, [at(q, turned(k, point)) for point in S["socket_body"]])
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
        row, col = row_net(side, k['row'], plain), k["col"]
        a, b = contacts(k)
        joints.setdefault(col, []).extend(at(s, b) for s in k["switches"])
        low = min(k["switches"], key=lambda s: s[1])
        joints.setdefault(row, []).append(at(low, a))
        if k["kind"] == "pair":
            high = max(k["switches"], key=lambda s: s[1])
            for end in (at(high, CONTACT_A), at(low, CONTACT_A)):
                if not any(net.startswith("pair") and end in pts
                           for net, pts, _, _ in grooves):
                    faults.append(f"{k['legend']}: jumper does not reach a contact")
    for net, points in joints.items():
        mine = [pts for n, pts, _, _ in grooves
                if n == net or n == "duct" or (n == "rows" and net[0] == "R")]
        reached = [pts for pts in mine
                   if any(abs(p[0] - EXIT[side]) < 0.01 for p in pts)]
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
    if LANES:
        faults += shared_grooves(grooves)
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
    faults = check(1, test_keys())
    total += len(faults)
    print(f"2 x 2 test board: {len(test_keys())} inputs, {len(faults)} faults")
    for f in faults:
        print("   ", f)
    inputs = sum(len(local_keys(s)) for s in (-1, 1))
    print(f"matrix {len(ROWS)} rows per half x {len(LEFT_COLS) + len(RIGHT_COLS)} columns, "
          f"{inputs} inputs, {ROW_PINS + len(LEFT_COLS) + len(RIGHT_COLS)} pins")
    return total


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
