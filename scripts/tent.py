"""Positions for the tented ("prism") case: flat centre ridge, sloped halves.

usage: python scripts/tent.py DEGREES [OUTPUT]   writes tent_data.scad

layout.py stays the unfolded plate. It is folded along x = +/-RIDGE, so key
spacing on each slope is unchanged and the footprint gets slightly narrower.
"""
import math
import sys

import layout as L
import switches
import wiring as W
from paths import SCRIPTS

RIDGE = 10.0     # half width of the flat centre ridge
CELL = (20.0, 40.0)  # 902040 Li-Po, across x along (as listed, 9 mm thick)
TOUCHPAD = (43.0, 40.0)  # Azoteq TPS43, across x along
TOUCHPAD_Y = -32.1       # its centre, just in front of the screen
DECK_RIM = 3.0           # flat rim around the touchpad
BOSS = 5.0
BOARD_STOPS = 5   # per half, standoffs that stop a board lifting
BOARD_SCREWS = 2  # per half, how many of those standoffs take a screw
STANDOFF = 4.6
# room a hotswap socket takes, in the switch's own frame
SOCKET_X, SOCKET_Y = switches.S["socket_room"]
BELOW = switches.S["below"]   # plate top to the underside of a socket board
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


def rounded(cx, cy, w, h, r):
    """Rectangle with rounded corners, the same shape as deck_2d() in tent.scad."""
    points = []
    for sx, sy, first in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for step in range(7):
            a = math.radians(first + 15 * step)
            points.append((cx + sx * (w / 2 - r) + r * math.cos(a),
                           cy + sy * (h / 2 - r) + r * math.sin(a)))
    return points


def under_plate(key):
    """Each switch of a key at plate level.

    Finer than layout.body(), which fills the space between two switches.
    """
    return [L.rect(x, y, L.SWITCH, L.SWITCH, key["deg"])
            for x, y in L.switches(key)] + L.stabiliser(key)


def main(deg, output):
    keys = L.keys_at(L.HALF_OFFSET)
    edge, board = L.case_outline(L.HALF_OFFSET, keys)
    screen_y, screen = L.screen_spot(keys, edge, board)
    board_top = max(y for _, y in board)
    cradle = L.rect(0, board_top - L.BOARD[1] / 2 - 0.7,
                    L.BOARD[0] + 2.8, L.BOARD[1] + 1.4)
    # switches lean towards the ridge below the plate, so keep bosses further off
    spare = 0.4 + BELOW * math.sin(math.radians(deg))
    # under the plate: each switch body and its socket
    body = switches.S["cut"] + 0.2
    bodies = [L.rect(x, y, body, body, k["deg"])
              for k in keys for x, y in L.switches(k)]
    for k, (x, y) in ((k, p) for k in keys for p in L.switches(k)):
        turn = k["deg"] + L.switch_turn(k)
        a = math.radians(turn)
        mid = ((SOCKET_X[0] + SOCKET_X[1]) / 2, (SOCKET_Y[0] + SOCKET_Y[1]) / 2)
        bodies.append(L.rect(
            x + mid[0] * math.cos(a) - mid[1] * math.sin(a),
            y + mid[0] * math.sin(a) + mid[1] * math.cos(a),
            SOCKET_X[1] - SOCKET_X[0], SOCKET_Y[1] - SOCKET_Y[0], turn))
    bodies += [part for k in keys for part in L.stabiliser(k)]

    deck = rounded(0, TOUCHPAD_Y, TOUCHPAD[0] + 2 * DECK_RIM,
                   TOUCHPAD[1] + 2 * DECK_RIM, 4 + DECK_RIM)
    tight = min(L.gap(deck, part) for k in keys for part in under_plate(k))
    if tight < 1.0:
        raise SystemExit(f"touchpad deck is {tight:.2f} mm from a switch")
    blocked = L.indexed(bodies)
    keep_clear = L.indexed([cradle, screen, deck])
    wires = L.indexed(W.boxes())        # no screw goes through a wire groove

    def free(x, y, from_edge, room):
        if abs(abs(x) - RIDGE) <= 3.5:
            return False
        if abs(x) < L.TAB_HALF + 3 and y > L.back(L.HALF_OFFSET)[1] - 3:
            return False            # the centre piece is there, not a half
        boss = [(x + BOSS / 2 * math.cos(math.radians(a)),     # round, as printed
                 y + BOSS / 2 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
        return (not L.near(boss, blocked, room) and not L.near(boss, keep_clear, 0.4)
                and not L.near(boss, wires, 0.8)
                and L.edge_clearance([(x, y), (x + 0.01, y), (x, y + 0.01)],
                                     edge) >= from_edge)

    xs, ys = zip(*edge)
    grid = [(float(x), float(y))
            for x in range(int(min(xs)), int(max(xs)) + 1)
            for y in range(int(min(ys)), int(max(ys)) + 1)]
    spots = [p for p in grid if free(*p, 3.2, spare)]
    # The trimmed outline leaves little room at the outer ends. There a boss may
    # merge into the wall: switches lean away from it, so less room is needed.
    ends = [p for p in grid if abs(p[0]) > 80 and free(*p, 2.4, 0.6)]
    # the same for each half: one screw in the back corner, one near the ridge to
    # hold the ledge of the centre piece down, and one as far from both as it goes
    screws = []
    for sign in (-1, 1):
        corner = max((p for p in ends if p[0] * sign > 0),
                     key=lambda p: p[1] + abs(p[0]) / 3)
        anywhere = [p for p in spots + ends if p[0] * sign > 0]
        mine = [corner]
        near_ridge = next(found for limit in (30, 40, 55)
                          if (found := [p for p in anywhere if abs(p[0]) < limit]))
        for choice in (near_ridge, anywhere):
            mine.append(max(choice, key=lambda p: min(math.dist(p, c) for c in mine)))
        screws += mine
    board_stops, board_screws = [], []
    for sign in (-1, 1):
        # the same switch squares that board_2d() in tent.scad wraps
        off = switches.S["stop_centre"]
        halves = [L.rect(x + off * math.cos(math.radians(k["deg"] + L.switch_turn(k))),
                         y + off * math.sin(math.radians(k["deg"] + L.switch_turn(k))),
                         19.5, 18.0, k["deg"])
                  for k in keys if k["pos"][0] * sign > 0
                  for x, y in L.switches(k)]
        centres = [p for k in keys if k["pos"][0] * sign > 0 for p in L.switches(k)]
        lower, upper = L.hull_chains([p for b in halves for p in b], 0.0)
        region = lower + upper

        def holds(x, y):
            post = L.rect(x, y, STANDOFF, STANDOFF)
            return (x * sign > BOARD_INNER + 3
                    and not L.near(post, blocked, 0.3)
                    and L.gap(post, deck) >= 0.8
                    and all(math.dist((x, y), c) >= 6.5 for c in screws)
                    and L.edge_clearance(post, region) >= 0.0
                    and L.edge_clearance(post, edge) >= 2.6)

        found = [(x / 2, y / 2) for x in range(-260, 261) for y in range(-130, 91)
                 if x * sign > 0
                 and min(math.dist((x / 2, y / 2), c) for c in centres) < 16
                 and holds(x / 2, y / 2)]
        # A stop only touches the top of a board. A screw goes through it, so it
        # has to miss the wire grooves. Screw the two such spots furthest apart.
        clear = [p for p in found
                 if not L.near(L.rect(*p, STANDOFF, STANDOFF), wires, 0.3)]
        ends = L.hull_chains(clear, 0.01)
        outline = ends[0] + ends[1]
        fixed = max(((a, b) for a in outline for b in outline),
                    key=lambda ab: math.dist(*ab))
        picked = list(fixed)
        while len(picked) < BOARD_STOPS:
            picked.append(max(found, key=lambda p: min(math.dist(p, c) for c in picked)))
        print(f"  half {sign:+d}: stops {[(round(x), round(y)) for x, y in picked]}, "
              f"screws {[(round(x), round(y)) for x, y in fixed]}")
        board_stops += picked
        board_screws += list(fixed)[:BOARD_SCREWS]

    key_rows = []
    for k in keys:
        key_rows += [(*p, k["deg"] + L.switch_turn(k)) for p in L.switches(k)]
    folded = [fold(p, deg) for p in split_at_folds(edge)]

    switches.write_scad()
    W.write_scad()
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
        stabs = [(*k["pos"], k["deg"], k["wire"]) for k in keys if k["stab"]]
        f.write(f"stabs = {rows(stabs) if stabs else '[]'};  // x, y, angle, wire side\n")
        top, notch = L.back(L.HALF_OFFSET)     # the flat end behind the screen
        f.write(f"tab_half = {num(fold((L.TAB_HALF, 0), deg)[0])};\n")
        f.write(f"tab_low = {num(notch)};\n")
        f.write(f"screws = {rows([fold(p, deg) for p in screws])};\n")
        f.write(f"touchpad_size = [{num(TOUCHPAD[0])}, {num(TOUCHPAD[1])}];\n")
        f.write(f"touchpad_y = {num(TOUCHPAD_Y)};\n")
        f.write(f"deck_rim = {num(DECK_RIM)};\n")
        f.write(f"board_size = [{num(L.BOARD[0])}, {num(L.BOARD[1])}];\n")
        f.write(f"board_top = {num(board_top)};\n")
        f.write(f"oled_size = [{num(L.SCREEN[0])}, {num(L.SCREEN[1])}];\n")
        f.write(f"oled_y = {num(screen_y)};\n")
        f.write(f"battery_size = [{num(CELL[0])}, {num(CELL[1])}];\n")
        f.write(f"battery_y = {num(board_top - L.BOARD[1] / 2)};\n")

    w = max(x for x, _ in folded) - min(x for x, _ in folded)
    print("  touchpad deck to nearest switch %.1f mm" % tight)
    print("  case screws", [(round(x), round(y)) for x, y in screws])
    print(f"{deg} deg: footprint {w:.1f} x {max(ys) - min(ys):.1f} mm, "
          f"screws {len(screws)} of {len(spots)} spots")
    print("  ridge to nearest cut-out body %.1f mm" % min(
        min(abs(x) for x, _ in b) - RIDGE for b in bodies))


if __name__ == "__main__":
    main(float(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else SCRIPTS / "tent_data.scad")
