"""Positions for the tented ("prism") case: flat centre ridge, sloped halves.

usage: python tent.py DEGREES [OUTPUT]   writes tent_data.scad for tent.scad

layout.py stays the unfolded plate. It is folded along x = +/-RIDGE, so key
spacing on each slope is unchanged and the footprint gets slightly narrower.
"""
import math
import sys

import layout as L

RIDGE = 10.0     # half width of the flat centre ridge
CELL = (20.0, 40.0)  # 902040 Li-Po, across x along (as listed, 9 mm thick)
SCREWS = 6        # case screws, lid to top
BOSS = 5.0
BOARD_STOPS = 5   # per half, standoffs that stop a board lifting
BOARD_SCREWS = 2  # per half, how many of those standoffs take a screw
STANDOFF = 4.6
# room a switch and its hotswap socket take, in the switch's own frame
SOCKET_X, SOCKET_Y = (-9.4, 8.1), (-7.8, 7.8)
BOARD_INNER = 14.5  # socket boards stop this far from the middle (as tent.scad)


def fold(point, deg):
    """Plate coordinates to the position seen from above."""
    x, y = point
    if abs(x) <= RIDGE:
        return x, y
    return math.copysign(RIDGE + (abs(x) - RIDGE) * math.cos(math.radians(deg)), x), y


def split_at_folds(edge):
    out = []
    for a, b in zip(edge, edge[1:] + edge[:1]):
        out.append(a)
        cuts = []
        for line in (-RIDGE, RIDGE):
            if (a[0] - line) * (b[0] - line) < 0:
                t = (line - a[0]) / (b[0] - a[0])
                cuts.append((t, (line, a[1] + t * (b[1] - a[1]))))
        out += [p for _, p in sorted(cuts)]
    return out


def num(v):
    return f"{v:.3f}"


def rows(items):
    return "[" + ",\n  ".join("[" + ", ".join(num(v) for v in p) + "]" for p in items) + "]"


def main(deg, output):
    keys = L.keys_at(L.HALF_OFFSET)
    edge, board = L.case_outline(L.HALF_OFFSET, keys)
    screen_y, screen = L.screen_spot(keys, edge, board)
    board_top = max(y for _, y in board)
    cradle = L.rect(0, board_top - L.BOARD[1] / 2 - 0.7,
                    L.BOARD[0] + 2.8, L.BOARD[1] + 1.4)
    # switches lean towards the ridge below the plate, so keep bosses further off
    spare = 0.4 + 8.5 * math.sin(math.radians(deg))
    bodies = [L.body(k) for k in keys]
    for k in keys:
        a = math.radians(k["deg"])
        mid = ((SOCKET_X[0] + SOCKET_X[1]) / 2, (SOCKET_Y[0] + SOCKET_Y[1]) / 2)
        bodies.append(L.rect(
            k["pos"][0] + mid[0] * math.cos(a) - mid[1] * math.sin(a),
            k["pos"][1] + mid[0] * math.sin(a) + mid[1] * math.cos(a),
            SOCKET_X[1] - SOCKET_X[0], SOCKET_Y[1] - SOCKET_Y[0], k["deg"]))

    def free(x, y):
        boss = L.rect(x, y, BOSS, BOSS)
        return (L.edge_clearance([(x, y), (x + 0.01, y), (x, y + 0.01)], edge) >= 3.2
                and all(L.gap(boss, b) >= spare for b in bodies)
                and L.gap(boss, cradle) >= 0.4 and L.gap(boss, screen) >= 0.4
                and abs(abs(x) - RIDGE) > 3.5)

    xs, ys = zip(*edge)
    spots = [(float(x), float(y))
             for x in range(int(min(xs)), int(max(xs)) + 1)
             for y in range(int(min(ys)), int(max(ys)) + 1) if free(x, y)]
    screws = [min(spots)]
    while len(screws) < SCREWS:
        screws.append(max(spots, key=lambda p: min(math.dist(p, c) for c in screws)))

    board_stops, board_screws = [], []
    for sign in (-1, 1):
        # the same switch squares that board_2d() in tent.scad wraps
        halves = [L.rect(k["pos"][0] - 0.25 * math.cos(math.radians(k["deg"])),
                         k["pos"][1] - 0.25 * math.sin(math.radians(k["deg"])),
                         19.5, 18.0, k["deg"])
                  for k in keys if k["pos"][0] * sign > 0]
        centres = [k["pos"] for k in keys if k["pos"][0] * sign > 0]
        lower, upper = L.hull_chains([p for b in halves for p in b], 0.0)
        region = lower + upper

        def holds(x, y):
            post = L.rect(x, y, STANDOFF, STANDOFF)
            return (x * sign > BOARD_INNER + 3
                    and all(L.gap(post, b) >= 0.3 for b in bodies)
                    and all(math.dist((x, y), c) >= 6.5 for c in screws)
                    and L.edge_clearance(post, region) >= 0.0
                    and L.edge_clearance(post, edge) >= 2.6)

        found = [(x / 2, y / 2) for x in range(-260, 261) for y in range(-130, 91)
                 if x * sign > 0
                 and min(math.dist((x / 2, y / 2), c) for c in centres) < 16
                 and holds(x / 2, y / 2)]
        picked = [max(found, key=lambda p: p[1] + abs(p[0]) / 3)]
        while len(picked) < BOARD_STOPS:
            picked.append(max(found, key=lambda p: min(math.dist(p, c) for c in picked)))
        # screw the pair that is furthest apart, the rest only touch the board
        fixed = max(((a, b) for i, a in enumerate(picked) for b in picked[i + 1:]),
                    key=lambda ab: math.dist(*ab))
        print(f"  half {sign:+d}: stops {[(round(x), round(y)) for x, y in picked]}, "
              f"screws {[(round(x), round(y)) for x, y in fixed]}")
        board_stops += picked
        board_screws += list(fixed)[:BOARD_SCREWS]

    key_rows = []
    for k in keys:
        axis = 0
        if k["stab"]:
            axis = 1 if k["h"] > k["w"] else 2
        key_rows.append((*k["pos"], k["deg"], axis))
    folded = [fold(p, deg) for p in split_at_folds(edge)]

    with open(output, "w", encoding="utf-8") as f:
        f.write("// Generated by tent.py - edit layout.py instead.\n")
        f.write(f"tilt = {num(deg)};\n")
        f.write(f"ridge = {num(RIDGE)};\n")
        f.write(f"reach = {num(max(abs(k['pos'][0]) for k in keys))};  // outermost switch\n")
        f.write(f"outline = {rows(folded)};\n")
        f.write(f"plate_outline = {rows(edge)};  // before folding\n")
        f.write(f"board_stops = {rows(board_stops)};  // plate coordinates\n")
        f.write(f"board_screws = {rows(board_screws)};  // the stops with a screw\n")
        f.write(f"keys = {rows(key_rows)};\n")
        f.write(f"screws = {rows([fold(p, deg) for p in screws])};\n")
        f.write(f"board_size = [{num(L.BOARD[0])}, {num(L.BOARD[1])}];\n")
        f.write(f"board_top = {num(board_top)};\n")
        f.write(f"oled_size = [{num(L.SCREEN[0])}, {num(L.SCREEN[1])}];\n")
        f.write(f"oled_y = {num(screen_y)};\n")
        f.write(f"battery_size = [{num(CELL[0])}, {num(CELL[1])}];\n")
        f.write(f"battery_y = {num(board_top - L.BOARD[1] / 2)};\n")

    w = max(x for x, _ in folded) - min(x for x, _ in folded)
    inner = [L.box(k) for k in keys]
    print("  case screws", [(round(x), round(y)) for x, y in screws])
    print(f"{deg} deg: footprint {w:.1f} x {max(ys) - min(ys):.1f} mm, "
          f"screws {len(screws)} of {len(spots)} spots")
    print("  ridge to nearest cut-out body %.1f mm" % min(
        min(abs(x) for x, _ in b) - RIDGE for b in bodies))
    del inner


if __name__ == "__main__":
    main(float(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "tent_data.scad")
