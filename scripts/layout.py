"""2D layout of the split-angle steno board (units: mm, y points away from you).

Asterisk-style arrangement: merged S, tall '*', '#' on a
third thumb key.
A 0.91" OLED sits on top of the Feather (dashed) between the halves, and the
case is cut back into a V at both the back and the front, with the screen and
the touchpad standing out between two pairs of notches.
Writes layout.svg (true size, print at 100 %) and layout.png (preview).
"""
import math

from PIL import Image, ImageDraw, ImageFont

from paths import RENDERS
from switches import S as SPEC, STAB

# ---- parameters -------------------------------------------------------------
PITCH = 19.0            # switch centre to centre
CAP = 18.0              # keycap width, and depth of a normal key
ANGLE = 25.0            # rotation of each half, degrees
HALF_OFFSET = 27.5      # each '*' column centre to the middle of the board
BACK_MIDDLE = 36.5      # sets how far back the middle reaches, for screen and board
THUMB_DROP = 30.0       # bottom finger row to thumb row, centre to centre
THUMB_DEPTH = 22.0      # thumb keycap depth
CORNER = 2.0            # keycap corners
ROUND_END = 8.0         # lower corners of the bottom-row and thumb keys
BOTTOM_TAIL = 3.0       # bottom-row caps reach this far below the usual size, so
                        # that their round ends start lower
BOARD = (22.9, 50.8)    # Feather nRF52840 Express, width x length
BATTERY = (40.0, 20.0)  # Li-Po 902040, 700 mAh: 20 x 40 x 9 as listed
BATTERY_AT = (0.0, 3.5, 90.0)  # x, y, degrees: under the Feather
SCREEN = (12.0, 38.0)   # 0.91in OLED module, long side front to back
WINDOW = (6.5, 23.0)    # visible opening, approximate: measure the module
SWITCH = SPEC["body"]   # widest part of a switch
EDGE = 4.0              # case edge beyond keycaps
WALL = 1.8              # case edge to the USB end of the board (case wall + gap)
TAB_HALF = 14.5         # half width of the screen end between the two back notches
TAB_ROUND = 3.5         # its corners
FRONT_FILLET = 8.0      # inside corner where the front edge turns beside the thumbs
NOTCH_TOP = -25.0       # how far back the cut between thumbs and touchpad reaches
NOTCH_ROUND = 4.0       # rounding at the end of that cut

# columns, left to right. One legend = merged 2u key, two = top and bottom keys
LEFT = [("S",), ("T", "K"), ("P", "W"), ("H", "R"), ("*",)]
RIGHT = [("*",), ("F", "R"), ("P", "B"), ("L", "G"), ("T", "S"), ("D", "Z")]
# thumbs: (legend, column position within the half)
LEFT_THUMBS = [("#", 1.60), ("A", 2.65), ("O", 3.70)]
RIGHT_THUMBS = [("E", 0.30), ("U", 1.35), ("#", 2.40)]


def rect(cx, cy, w, h, deg=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + x * c - y * s, cy + x * s + y * c)
            for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2),
                         (w / 2, h / 2), (-w / 2, h / 2))]


def turn(x, y, inner_x, deg):
    """Point in a half's own frame ('*' column at 0, 0) to board coordinates."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return inner_x + x * c - y * s, x * s + y * c


def cap_outline(key):
    """Keycap outline in the key's own frame, anticlockwise from the right side.

    Keys at the bottom of a column have a round lower end. "tail" lengthens a
    cap downwards without moving its switch.
    """
    w, h = key["w"] / 2, key["h"] / 2
    low = ROUND_END if key["round"] else CORNER
    points = []
    for cx, cy, r, first in ((w - CORNER, h - CORNER, CORNER, 0),
                             (-w + CORNER, h - CORNER, CORNER, 90),
                             (-w + low, -h - key["tail"] + low, low, 180),
                             (w - low, -h - key["tail"] + low, low, 270)):
        points += arc(cx, cy, r, first, first + 90, 9)
    return points


def cap_shape(key):
    """The keycap outline where it sits on the board."""
    c, s = math.cos(math.radians(key["deg"])), math.sin(math.radians(key["deg"]))
    x0, y0 = key["pos"]
    return [(x0 + x * c - y * s, y0 + x * s + y * c) for x, y in cap_outline(key)]


def half(columns, thumbs, inner_col, inner_x, deg):
    """Keys of one half, rotated about the centre of its '*' column."""

    def key(legend, col, y, w=CAP, h=CAP, round_end=False, tail=0.0, wire=0):
        tall = h >= CAP + PITCH
        pos = turn((col - inner_col) * PITCH, y, inner_x, deg)
        return {"legend": legend, "pos": pos, "w": w, "h": h, "deg": deg,
                "round": round_end, "tail": tail,
                "pair": tall and SPEC["tall"] == "pair",    # on two switches
                "stab": tall and SPEC["tall"] == "stab",    # one, and a stabiliser
                "wire": wire}     # the side its wire is on: towards the other keys

    keys = []
    for i, column in enumerate(columns):
        if len(column) == 1:
            keys.append(key(column[0], i, 0, h=CAP + PITCH, round_end=True,
                            tail=BOTTOM_TAIL, wire=1 if i == 0 else -1))
        else:
            keys.append(key(column[0], i, PITCH / 2))
            keys.append(key(column[1], i, -PITCH / 2, round_end=True,
                            tail=BOTTOM_TAIL))
    for legend, col in thumbs:
        keys.append(key(legend, col, -PITCH / 2 - THUMB_DROP, h=THUMB_DEPTH,
                        round_end=True))
    return keys


def gap(a, b):
    """Separation of two convex polygons (negative if they overlap)."""
    best = -1e9
    for poly in (a, b):
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            n = math.hypot(x2 - x1, y2 - y1)
            ax, ay = (y2 - y1) / n, -(x2 - x1) / n
            pa = [x * ax + y * ay for x, y in a]
            pb = [x * ax + y * ay for x, y in b]
            best = max(best, min(pb) - max(pa), min(pa) - max(pb))
    return best


def near(shape, others, margin):
    """False when no shape in `others` can be closer than `margin` to `shape`."""
    cx = sum(x for x, _ in shape) / len(shape)
    cy = sum(y for _, y in shape) / len(shape)
    reach = max(math.hypot(x - cx, y - cy) for x, y in shape) + margin
    for centre, radius, other in others:
        if math.hypot(centre[0] - cx, centre[1] - cy) < reach + radius \
                and gap(shape, other) < margin:
            return True
    return False


def indexed(shapes):
    """Shapes with their centre and radius, ready for near()."""
    out = []
    for shape in shapes:
        centre = (sum(x for x, _ in shape) / len(shape),
                  sum(y for _, y in shape) / len(shape))
        out.append((centre, max(math.dist(centre, p) for p in shape), shape))
    return out


def box(key):
    """The rectangle around a keycap."""
    x, y = key["pos"]
    half_tail = key["tail"] / 2
    a = math.radians(key["deg"])
    return rect(x + half_tail * math.sin(a), y - half_tail * math.cos(a),
                key["w"], key["h"] + key["tail"], key["deg"])


def keys_at(offset):
    return (half(LEFT, LEFT_THUMBS, len(LEFT) - 1, -offset, -ANGLE)
            + half(RIGHT, RIGHT_THUMBS, 0, offset, ANGLE))


def switches(key):
    """Centres of the switches under a key."""
    if key["pair"]:         # one tall cap on two switches, wired as one
        along = [(0.0, -PITCH / 2), (0.0, PITCH / 2)]
    else:
        along = [(0.0, 0.0)]
    x, y = key["pos"]
    c, s = math.cos(math.radians(key["deg"])), math.sin(math.radians(key["deg"]))
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in along]


def switch_turn(key):
    """The switch of a stabilised key is turned round: its socket then lies
    clear of the wires' way to the controller."""
    return 180.0 if key["stab"] else 0.0


def stabiliser(key):
    """Space a stabiliser takes in and under the plate, if the key has one."""
    if not key["stab"]:
        return []
    a = math.radians(key["deg"])
    x, y = key["pos"]
    across = key["wire"] * STAB["shift"]
    return [rect(x + across * math.cos(a), y + across * math.sin(a),
                 STAB["cut"][1], 2 * STAB["reach"], key["deg"])]


def body(key):
    """Space the switch or switches of a key take up under the plate."""
    h = SWITCH + (PITCH if key["pair"] or key["stab"] else 0)
    return rect(*key["pos"], SWITCH, h, key["deg"])


def screen_spot(keys, edge, board):
    """Rear-most position over the Feather that no keycap covers."""
    top = max(y for _, y in board)
    y = top - SCREEN[1] / 2
    while y > top - BOARD[1]:
        screen = rect(0, y, *SCREEN)
        if min(gap(screen, box(k)) for k in keys) >= 1.0                 and edge_clearance(screen, edge) >= WALL:
            return y, screen
        y -= 0.25
    raise SystemExit("the screen does not fit between the halves")


def hull_chains(points, radius):
    """Lower and upper chains of the convex outline `radius` outside points."""
    pts = sorted({(x + radius * math.cos(math.radians(a)),
                   y + radius * math.sin(math.radians(a)))
                  for x, y in points for a in range(0, 360, 6)})

    def chain(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    return chain(pts), chain(pts[::-1])


def back(offset):
    """The back edge: how far the screen end reaches, and where its notches end.

    Also a function giving the height at `x` of the left half's straight edge.
    """
    def along(y, x):
        """Height at `x` of the left half's line `y` behind its '*' column."""
        (x1, y1), (x2, y2) = (turn(u, y, -offset, -ANGLE) for u in (-100.0, 0.0))
        return y1 + (y2 - y1) * (x - x1) / (x2 - x1)

    top = along(BACK_MIDDLE, -7.0)          # room for the screen and the board
    notch = along(PITCH / 2 + CAP / 2 + EDGE, -TAB_HALF)
    return top, notch


def case_outline(offset, keys):
    """Case outline: notches beside the screen end, trimmed to the keys elsewhere.

    Also places the board.
    """
    # the edge runs EDGE outside the keycaps, so its corners follow theirs
    _, upper = hull_chains([p for k in keys for p in cap_shape(k)], EDGE)

    # back: follow the top finger row in to a notch, round the screen end
    top, notch = back(offset)
    end_x = -(len(LEFT) - 1) * PITCH - CAP / 2 + CORNER
    ax, ay = turn(end_x, PITCH / 2 + CAP / 2 + EDGE, -offset, -ANGLE)
    corner = (-TAB_HALF, notch)
    run = math.dist((ax, ay), corner)
    start = [c + (a - c) * NOTCH_ROUND / run for a, c in zip((ax, ay), corner)]
    finish = (corner[0], corner[1] + NOTCH_ROUND)
    bend = [tuple((1 - t) ** 2 * s + 2 * (1 - t) * t * c + t * t * e
                  for s, c, e in zip(start, corner, finish))
            for t in (i / 6 for i in range(7))]
    inset = TAB_HALF - TAB_ROUND
    upper = ([p for p in upper if p[0] > -ax] + [(-ax, ay)]
             + [(-x, y) for x, y in bend]
             + arc(inset, top - TAB_ROUND, TAB_ROUND, 0, 90)
             + arc(-inset, top - TAB_ROUND, TAB_ROUND, 90, 180)
             + bend[::-1] + [(ax, ay)]
             + [p for p in upper if p[0] < ax])

    board = rect(0, top - WALL - BOARD[1] / 2, *BOARD)

    # front: hug the bottom row, drop round each thumb cluster, come back beside
    # the touchpad and meet in the middle (the touchpad deck is added in 3D)
    apex_stars = [y for k in keys if k["legend"] == "*" for _, y in box(k)]
    apex = min(min(apex_stars), min(y for _, y in board)) - EDGE
    left = front_side(offset, -1)
    right = front_side(offset, 1)
    lower = left + [(0.0, apex)] + right[::-1]
    joined = lower + upper
    edge = [p for i, p in enumerate(joined) if math.dist(p, joined[i - 1]) > 0.05]
    return edge, board


def arc(cx, cy, radius, first, last, steps=8):
    return [(cx + radius * math.cos(math.radians(first + (last - first) * i / steps)),
             cy + radius * math.sin(math.radians(first + (last - first) * i / steps)))
            for i in range(steps + 1)]


def front_side(offset, side):
    """Front edge of one half, from its outer corner round the thumbs to the end
    of the cut between them and the touchpad.

    side = -1 left, +1 right. Worked out in the half's own frame for the right
    hand and mirrored for the left.
    """
    columns, thumbs = (LEFT, LEFT_THUMBS) if side < 0 else (RIGHT, RIGHT_THUMBS)
    inner_col = len(LEFT) - 1 if side < 0 else 0
    cols = [(c - inner_col) * PITCH * side for _, c in thumbs]  # outward positive
    outer_key = (len(columns) - 1) * PITCH + CAP / 2
    thumb_outer = max(cols) + CAP / 2
    thumb_inner = min(cols) - CAP / 2
    row = -PITCH / 2 - CAP / 2 - BOTTOM_TAIL                 # under the bottom row
    low = -PITCH / 2 - THUMB_DROP - THUMB_DEPTH / 2          # under the thumbs
    beside = thumb_outer + EDGE
    r = FRONT_FILLET
    # arcs share their centres with the rounded corners of the keycaps
    points = (arc(outer_key - ROUND_END, row + ROUND_END, ROUND_END + EDGE,
                  -ANGLE, -90, 12)
              + arc(beside + r, row - EDGE - r, r, 90, 180)
              + arc(thumb_outer - ROUND_END, low + ROUND_END, ROUND_END + EDGE,
                    0, -90, 12)
              + arc(thumb_inner + ROUND_END, low + ROUND_END, ROUND_END + EDGE,
                    -90, -180, 12))

    def place(x, y):
        return turn(side * x, y, side * offset, side * ANGLE)

    # back along the inner side of the thumb keys, then round towards the middle
    x = thumb_inner - EDGE
    a = math.radians(ANGLE)
    corner = place(x, (NOTCH_TOP - x * math.sin(a)) / math.cos(a))
    below = place(x, low + ROUND_END)
    run = math.dist(below, corner)
    start = [c + (b - c) * NOTCH_ROUND / run for b, c in zip(below, corner)]
    end = (corner[0] - side * NOTCH_ROUND, corner[1])
    bend = [tuple((1 - t) ** 2 * s + 2 * (1 - t) * t * c + t * t * e
                  for s, c, e in zip(start, corner, end))
            for t in (i / 6 for i in range(7))]
    return [place(*p) for p in points] + bend


def edge_clearance(shape, edge):
    """Smallest distance from a shape to the case edge (negative if outside)."""
    worst = 1e9
    # sample along the sides too: the outline is concave at both V cuts
    samples = []
    for (ax, ay), (bx, by) in zip(shape, shape[1:] + shape[:1]):
        n = max(1, int(math.dist((ax, ay), (bx, by))))
        samples += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    for px, py in samples:
        inside, dist = False, 1e9
        for (x1, y1), (x2, y2) in zip(edge, edge[1:] + edge[:1]):
            if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
            dx, dy = x2 - x1, y2 - y1
            n = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / n)) if n else 0.0
            dist = min(dist, math.hypot(px - x1 - t * dx, py - y1 - t * dy))
        worst = min(worst, dist if inside else -dist)
    return worst


def main():
    keys = keys_at(HALF_OFFSET)
    edge, board = case_outline(HALF_OFFSET, keys)
    bx, by, bdeg = BATTERY_AT
    battery = rect(bx, by, *BATTERY, bdeg)
    screen_y, screen = screen_spot(keys, edge, board)

    M = 8
    x0, x1 = min(x for x, _ in edge) - M, max(x for x, _ in edge) + M
    y0, y1 = min(y for _, y in edge) - M, max(y for _, y in edge) + M + 8
    W, H = x1 - x0, y1 - y0
    S = 6  # preview pixels per mm
    img = Image.new("RGB", (round(W * S), round(H * S)), "white")
    d = ImageDraw.Draw(img)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" '
           f'height="{H:.1f}mm" viewBox="0 0 {W:.1f} {H:.1f}" font-family="Arial">',
           '<rect width="100%" height="100%" fill="white"/>']

    def tx(p):
        return p[0] - x0, y1 - p[1]

    def poly(points, fill):
        q = [tx(p) for p in points]
        svg.append('<polygon points="%s" fill="%s" stroke="black" stroke-width="0.3"/>'
                   % (" ".join(f"{x:.2f},{y:.2f}" for x, y in q), fill))
        d.polygon([(x * S, y * S) for x, y in q], fill=fill, outline="black")

    def text(p, label, mm, colour="black"):
        x, y = tx(p)
        svg.append(f'<text x="{x:.2f}" y="{y + mm * .35:.2f}" font-size="{mm}" '
                   f'fill="{colour}" text-anchor="middle">{label}</text>')
        d.text((x * S, y * S), label, fill=colour, anchor="mm",
               font=ImageFont.truetype("arial.ttf", round(mm * S)))

    def line(a, b, colour="black"):
        (ax, ay), (ex, ey) = tx(a), tx(b)
        svg.append(f'<line x1="{ax:.2f}" y1="{ay:.2f}" x2="{ex:.2f}" y2="{ey:.2f}" '
                   f'stroke="{colour}" stroke-width="0.6"/>')
        d.line([(ax * S, ay * S), (ex * S, ey * S)], fill=colour, width=4)

    def hidden(shape):
        """Dashed outline for a part that sits under the keys."""
        for a, b in zip(shape, shape[1:] + shape[:1]):
            n = max(1, round(math.dist(a, b) / 4))
            for i in range(n):
                line(*[(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n)
                       for t in (i, i + 0.6)], "#1d5fd0")

    poly(edge, "#f4f4f4")
    for k in keys:
        poly(cap_shape(k), "#ffffff")
        text(k["pos"], k["legend"], 6)
    top = max(y for _, y in board)
    hidden(board)
    hidden(battery)
    poly(screen, "#263238")
    poly(rect(0, screen_y, *WINDOW), "#7fd8ff")
    text((0, min(y for _, y in screen) - 3), "OLED", 3.5)
    text((0, min(y for _, y in board) + 4), "Feather", 3.5, "#1d5fd0")
    text((bx, by), "battery", 4, "#1d5fd0")
    text((0, top + 5), "USB", 3.5)
    line((x0 + 8, y1 - 8), (x0 + 58, y1 - 8))  # 50 mm print check bar
    text((x0 + 33, y1 - 4), "50 mm", 3.5)

    svg.append("</svg>")
    with open(RENDERS / "layout.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    img.save(RENDERS / "layout.png")

    polys = [box(k) for k in keys]
    shapes = [cap_shape(k) for k in keys]
    xs, ys = zip(*edge)
    print(f"case outline about {max(xs) - min(xs):.0f} x {max(ys) - min(ys):.0f} mm")
    print(f"keys {len(keys)}, on two switches {sum(k['pair'] for k in keys)}, "
          f"stabilised {sum(k['stab'] for k in keys)}, "
          f"{SPEC['label']} switches {sum(len(switches(k)) for k in keys)}")
    print("smallest keycap gap %.2f mm" % min(
        gap(a, b) for i, a in enumerate(polys) for b in polys[i + 1:]))
    print("smallest keycap-to-case-edge distance %.2f mm" % min(
        edge_clearance(p, edge) for p in shapes))
    print("board to case edge %.2f mm, battery to case edge %.2f mm" % (
        edge_clearance(board, edge), edge_clearance(battery, edge)))
    print("Feather to nearest switch %.2f mm" % min(gap(board, body(k)) for k in keys))
    print("screen to nearest keycap %.2f mm, to case edge %.2f mm" % (
        min(gap(screen, p) for p in polys), edge_clearance(screen, edge)))


if __name__ == "__main__":
    main()
