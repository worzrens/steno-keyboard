"""2D layout of the split-angle steno board (units: mm, y points away from you).

Asterisk-style arrangement with MX switches: number bars, merged S, tall '*'.
A 0.91" OLED sits on top of the Feather (dashed) between the halves, and the
case is cut back into a V at both the back and the front.
Writes layout.svg (true size, print at 100 %) and layout.png (preview).
"""
import math

from PIL import Image, ImageDraw, ImageFont

# ---- parameters -------------------------------------------------------------
PITCH = 19.0            # switch centre to centre
CAP = 18.0              # keycap width, and depth of a normal key
ANGLE = 25.0            # rotation of each half, degrees
HALF_OFFSET = 27.5      # each '*' column centre to the middle of the board
BAR_RISE = 17.0         # top finger row to number bar, switch centre to centre
BAR_DEPTH = 12.0        # number bar keycap depth
THUMB_DROP = 30.0       # bottom finger row to thumb row, centre to centre
THUMB_DEPTH = 22.0      # thumb keycap depth
BOARD = (22.9, 50.8)    # Feather nRF52840 Express, width x length
BATTERY = (30.0, 20.0)  # Li-Po 502030, 250 mAh: 20 x 30 x 5 as listed
BATTERY_AT = (85.0, -5.0, 25.0)  # x, y, degrees: between G and U
SCREEN = (12.0, 38.0)   # 0.91in OLED module, long side front to back
WINDOW = (6.5, 23.0)    # visible opening, approximate: measure the module
SWITCH = 15.6           # switch body below the plate
STABILISED = (16.0, 32.0)  # 2u switch with stabilisers, assumed footprint
EDGE = 4.0              # case edge beyond keycaps
WALL = 1.8              # case edge to the USB end of the board (case wall + gap)
USB_FLAT = 14.0         # flat at the bottom of the back V, for the USB opening

# columns, left to right. One legend = merged 2u key, two = top and bottom keys
LEFT = [("S",), ("T", "K"), ("P", "W"), ("H", "R"), ("*",)]
RIGHT = [("*",), ("F", "R"), ("P", "B"), ("L", "G"), ("T", "S"), ("D", "Z")]
# centres of the two 2u number-bar segments, in column units
LEFT_BAR = (0.5, 2.5)
RIGHT_BAR = (1.5, 3.5)
# thumbs: (legend, column position within the half)
LEFT_THUMBS = [("A", 2.65), ("O", 3.70)]
RIGHT_THUMBS = [("E", 0.30), ("U", 1.35)]


def rect(cx, cy, w, h, deg=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + x * c - y * s, cy + x * s + y * c)
            for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2),
                         (w / 2, h / 2), (-w / 2, h / 2))]


def turn(x, y, inner_x, deg):
    """Point in a half's own frame ('*' column at 0, 0) to board coordinates."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return inner_x + x * c - y * s, x * s + y * c


def cap_shape(key):
    """Outline to draw: keys at the bottom of a column get a round end."""
    c, s = math.cos(math.radians(key["deg"])), math.sin(math.radians(key["deg"]))
    w, h = key["w"] / 2, key["h"] / 2
    if key["round"]:
        r = 8.0
        pts = [(w, h), (-w, h)]
        for cx, start in ((-w + r, 180), (w - r, 270)):
            for step in range(10):
                a = math.radians(start + step * 10)
                pts.append((cx + r * math.cos(a), -h + r + r * math.sin(a)))
    else:
        pts = [(w, h), (-w, h), (-w, -h), (w, -h)]
    x0, y0 = key["pos"]
    return [(x0 + x * c - y * s, y0 + x * s + y * c) for x, y in pts]


def half(columns, bar, thumbs, inner_col, inner_x, deg):
    """Keys of one half, rotated about the centre of its '*' column."""

    def key(legend, col, y, w=CAP, h=CAP, round_end=False):
        pos = turn((col - inner_col) * PITCH, y, inner_x, deg)
        return {"legend": legend, "pos": pos, "w": w, "h": h, "deg": deg,
                "round": round_end, "stab": max(w, h) >= CAP + PITCH}

    keys = []
    for i, column in enumerate(columns):
        if len(column) == 1:
            keys.append(key(column[0], i, 0, h=CAP + PITCH, round_end=True))
        else:
            keys.append(key(column[0], i, PITCH / 2))
            keys.append(key(column[1], i, -PITCH / 2, round_end=True))
    for col in bar:
        keys.append(key("#", col, PITCH / 2 + BAR_RISE,
                        w=CAP + PITCH, h=BAR_DEPTH))
    for legend, col in thumbs:
        keys.append(key(legend, col, -PITCH / 2 - THUMB_DROP, h=THUMB_DEPTH))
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


def box(key):
    return rect(*key["pos"], key["w"], key["h"], key["deg"])


def keys_at(offset):
    return (half(LEFT, LEFT_BAR, LEFT_THUMBS, len(LEFT) - 1, -offset, -ANGLE)
            + half(RIGHT, RIGHT_BAR, RIGHT_THUMBS, 0, offset, ANGLE))


def body(key):
    """Space the switch (and stabilisers) takes up below the plate."""
    w, h = SWITCH, SWITCH
    if key["stab"]:
        w, h = STABILISED if key["h"] > key["w"] else STABILISED[::-1]
    return rect(*key["pos"], w, h, key["deg"])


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


def case_outline(offset, keys):
    """Convex outline with a V cut into the back and front. Also places the board."""
    lower, upper = hull_chains([p for k in keys for p in box(k)], EDGE)

    # back: follow the top of the number bars down to a short flat in the middle
    bar_x = (LEFT_BAR[0] - (len(LEFT) - 1)) * PITCH - (CAP + PITCH) / 2
    bar_y = PITCH / 2 + BAR_RISE + BAR_DEPTH / 2 + EDGE
    ax, ay = turn(bar_x, bar_y, -offset, -ANGLE)
    bx, by = turn(0, bar_y, -offset, -ANGLE)
    notch_y = ay + (by - ay) * (-USB_FLAT / 2 - ax) / (bx - ax)
    upper = ([p for p in upper if p[0] > -ax]
             + [(-ax, ay), (USB_FLAT / 2, notch_y), (-USB_FLAT / 2, notch_y), (ax, ay)]
             + [p for p in upper if p[0] < ax])

    board = rect(0, notch_y - WALL - BOARD[1] / 2, *BOARD)

    # front: from the inner corner of each thumb cluster up to a point
    thumb_x = (LEFT_THUMBS[-1][1] - (len(LEFT) - 1)) * PITCH + CAP / 2
    thumb_y = -PITCH / 2 - THUMB_DROP - THUMB_DEPTH / 2 - EDGE
    cx, cy = turn(thumb_x, thumb_y, -offset, -ANGLE)
    stars = [y for k in keys if k["legend"] == "*" for _, y in box(k)]
    apex = min(min(stars), min(y for _, y in board)) - EDGE
    lower = ([p for p in lower if p[0] < cx]
             + [(cx, cy), (0.0, apex), (-cx, cy)]
             + [p for p in lower if p[0] > -cx])
    return lower + upper, board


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
    with open("layout.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    img.save("layout.png")

    polys = [box(k) for k in keys]
    xs, ys = zip(*edge)
    print(f"case outline about {max(xs) - min(xs):.0f} x {max(ys) - min(ys):.0f} mm")
    print(f"keys {len(keys)}, stabilised 2u keys {sum(k['stab'] for k in keys)}")
    print("smallest keycap gap %.2f mm" % min(
        gap(a, b) for i, a in enumerate(polys) for b in polys[i + 1:]))
    print("smallest keycap-to-case-edge distance %.2f mm" % min(
        edge_clearance(p, edge) for p in polys))
    print("board to case edge %.2f mm, battery to case edge %.2f mm" % (
        edge_clearance(board, edge), edge_clearance(battery, edge)))
    print("Feather to nearest switch %.2f mm" % min(gap(board, body(k)) for k in keys))
    print("battery to nearest switch %.2f mm, to Feather %.2f mm" % (
        min(gap(battery, body(k)) for k in keys), gap(battery, board)))
    print("screen to nearest keycap %.2f mm, to case edge %.2f mm" % (
        min(gap(screen, p) for p in polys), edge_clearance(screen, edge)))


if __name__ == "__main__":
    main()
