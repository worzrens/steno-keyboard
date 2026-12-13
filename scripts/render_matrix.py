"""3D pictures of the 2 x 2 test board: its depths in colour, and fully wired.

usage: python scripts/render_matrix.py
writes renders/matrix_depths.png and renders/matrix_wired.png

The pictures are for reading only: the printed part is one colour.
"""
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

import wiring as W
from build import OPENSCAD
from paths import RENDERS, SCRIPTS
from switches import S

if not W.LANES:
    raise SystemExit("drawn only for the one-path-per-wire layout")

BOARD_T = 1.6 + S["socket_t"] + 0.05            # as in tent.scad
POCKET = S["socket_t"] + 0.05
DIODE_DEPTH = W.DIODE[1]
RIDGE_TOP = W.DEPTH - W.LANES["ridge"][0]
WIRE = W.WIRE_OD
TAB = 0.9                                       # height of a socket's contact
COLOURS = {"C6": "#1f5fd0", "C7": "#19b5d6", "R0": "#d62728", "R1": "#f08019"}
DEPTHS = [  # colour, depth below the face, what it is
    ("#d9d9d9", 0.0, "board face"),
    ("#f2d21b", RIDGE_TOP, "tops of the ridges between lanes"),
    ("#3b7dd8", W.DEPTH, "wire grooves and lanes"),
    ("#3fae5a", POCKET, "hotswap socket pockets"),
    ("#9b59b6", DIODE_DEPTH, "diode pockets"),
    ("#e03c31", W.DIP, "dip: a column passes under a row"),
]
FACE, RIDGE, GROOVE, SOCKET, DIODE, DIP = (c for c, _, _ in DEPTHS)


def point(p):
    return "[" + ", ".join(f"{v:.3f}" for v in p) + "]"


def tube(points, colour, size=WIRE):
    return (f'color("{colour}") tube([{", ".join(point(p) for p in points)}], '
            f"{size});\n")


def level(depth, radius=WIRE / 2):
    """Height of the middle of something that lies on a floor this deep."""
    return BOARD_T - depth + radius


def dip_depth(net, p, dips):
    """How deep the floor is under a column wire at p."""
    if net[0] != "C":
        return W.DEPTH
    depth = W.DEPTH
    for centre, angle, flat, back, ahead in dips:
        u = ((p[0] - centre[0]) * math.cos(math.radians(angle)) +
             (p[1] - centre[1]) * math.sin(math.radians(angle)))
        v = abs(-(p[0] - centre[0]) * math.sin(math.radians(angle)) +
                (p[1] - centre[1]) * math.cos(math.radians(angle)))
        if v < 0.3 and -back <= u <= ahead and abs(u) < flat + W.RAMP:
            slope = min(1.0, (flat + W.RAMP - abs(u)) / W.RAMP)
            depth = max(depth, W.DEPTH + (W.DIP - W.DEPTH) * slope)
    return depth


def wired_parts():
    keys = W.test_keys()
    grooves, diodes = W.test_route()
    dips = W.dips(grooves)
    end_x = W.TEST_BOX[0] - 3.0
    on_tab = BOARD_T - POCKET + TAB + WIRE / 2 - 0.15
    contacts_a = [W.at(k["switches"][0], W.CONTACT_A) for k in keys]
    out = []
    for k in keys:
        x, y = k["switches"][0]
        out.append(f"translate([{x}, {y}, {BOARD_T - POCKET}]) socket();\n")
    legs = [p for _, p, _, _ in grooves
            if len(p) == 2 and any(math.dist(p[0], a) < 0.01 for a in contacts_a)]
    # diodes: a lead from the contact, the glass body, a lead to the row
    for (_, centre, angle, _), (start, end) in zip(diodes, legs):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        z = level(DIODE_DEPTH, 0.9) + 0.05
        along = lambda t: (centre[0] + c * t, centre[1] + s * t, z)
        out.append(tube([(*start, on_tab), (*start, on_tab), along(-2.4),
                         along(-1.9)], "#b8bcc2", 0.5))
        out.append(tube([along(1.9), along(2.4), (*end, level(W.DEPTH))],
                        "#b8bcc2", 0.5))
        out.append(tube([along(-1.75), along(1.75)], "#e8601c", 1.8))
        out.append(tube([along(0.75), along(1.15)], "#141414", 1.86))
        out.append(tube([(*end, level(W.DEPTH)), (*end, level(W.DEPTH))],
                        "#cfd3d8", 1.3))
    # wires, bare where they are soldered
    for net, colour in COLOURS.items():
        paths = [p for n, p, _, _ in grooves if n == net and p not in legs]
        path = [paths[0][0]]
        for p in paths:
            path += p[1:]
        path.append((end_x - 6.0, path[-1][1]))
        if net[0] == "C":
            joints = [W.at(k["switches"][0], W.CONTACT_B) for k in keys
                      if k["col"] == net]
        else:
            joints = [leg[1] for leg, k in zip(legs, keys)
                      if f"R{k['row']}" == net]
        samples = []
        for a, b in zip(path, path[1:]):
            steps = max(1, int(math.dist(a, b) / 0.35))
            samples += [(a[0] + (b[0] - a[0]) * i / steps,
                         a[1] + (b[1] - a[1]) * i / steps) for i in range(steps)]
        samples.append(path[-1])
        run, bare = [], None
        for p in samples:
            near = min(math.dist(p, j) for j in joints)
            z = level(dip_depth(net, p, dips))
            if net[0] == "C" and near < 2.4:        # up onto the contact
                z += (on_tab - z) * min(1.0, (2.4 - near) / 1.4)
            state = near < 1.1
            if bare is not None and state != bare:
                run.append((*p, z))
                out.append(tube(run, "#c98b5a" if bare else colour,
                                0.45 if bare else WIRE))
                run = []
            run.append((*p, z))
            bare = state
        out.append(tube(run, "#c98b5a" if bare else colour, 0.45 if bare else WIRE))
        if net[0] == "C":
            for j in joints:
                out.append(f'color("#cfd3d8") translate([{j[0]}, {j[1]}, '
                           f"{on_tab - 0.2}]) scale([1, 1, 0.6]) sphere(d = 1.9);\n")
    return "".join(out)


def scene(wired):
    colours = (dict(face="#c9c9c9", ridge="#b4b4b4", groove="#a9a9a9",
                    socket="#a9a9a9", diode="#a9a9a9", dip="#a9a9a9") if wired else
               dict(face=FACE, ridge=RIDGE, groove=GROOVE, socket=SOCKET,
                    diode=DIODE, dip=DIP))
    tent = (SCRIPTS / "tent.scad").as_posix()
    text = f'''include <{tent}>

module tube(points, size) for (i = [0 : len(points) - 2])
    hull() for (p = [points[i], points[i + 1]])
        translate(p) sphere(d = size, $fn = 14);

module socket() difference() {{
    union() {{
        color("#232326") linear_extrude({POCKET - 0.1}) polygon(socket_body);
        color("#c4c8ce") for (t = socket_tabs) translate([t[0] + 0.2, t[1] + 0.5, 0])
            cube([t[2] - 0.4, t[3] - 1.0, {TAB}]);
    }}
    color("#232326") translate([0, 0, -1]) linear_extrude(5) socket_holes();
}}

module under(depth) translate([0, 0, board_t - depth]) linear_extrude(depth + 0.1)
    children();

module lane_gaps() for (r = matrix_ridges)
    translate([r[1], r[2], board_t - groove_depth]) rotate(r[3])
        translate([0, -r[5] / 2, 0]) cube([r[4], r[5], groove_depth + 0.1]);

module low_ridges() for (r = matrix_ridges)
    translate([r[1], r[2], board_t - groove_depth - 0.01]) rotate(r[3])
        rotate([90, 0, 90]) linear_extrude(r[4]) polygon(
            [[-ridge_size[1] / 2, 0], [ridge_size[1] / 2, 0],
             [ridge_size[2] / 2, ridge_size[0]], [-ridge_size[2] / 2, ridge_size[0]]]);

mirror([0, 1, 0]) {{
    difference() {{
        color("{colours["face"]}") matrix_slab(board_t);
        color("{colours["groove"]}") {{ lane_gaps(); under(groove_depth)
            matrix_grooves_2d(); }}
        color("{colours["diode"]}") under(diode_pocket[1]) matrix_diodes_2d();
        color("{colours["socket"]}") for (k = matrix_keys) translate(k)
            under(pocket_depth) socket_2d(socket_fit);
        color("{colours["dip"]}") translate([0, 0, board_t]) mirror([0, 0, 1])
            for (d = matrix_dips) dip(d);
        color("#555555") for (k = matrix_keys) translate([k[0], k[1], -1])
            linear_extrude(board_t + 2) socket_holes();
        color("#777777") for (p = matrix_screws) translate([p[0], p[1], -0.01]) {{
            cylinder(d = clear_d, h = board_t + 1);
            translate([0, 0, board_t - (sink_d - clear_d) / 2 + 0.02])
                cylinder(d1 = clear_d, d2 = sink_d, h = (sink_d - clear_d) / 2);
        }}
    }}
    color("{colours["ridge"]}") intersection() {{ low_ridges(); matrix_slab(board_t); }}
'''
    return text + (wired_parts() if wired else "") + "}\n"


def render(wired, camera, size, projection="p"):
    folder = Path(tempfile.mkdtemp(prefix="steno_render_"))
    source, picture = folder / "view.scad", folder / "view.png"
    source.write_text(scene(wired), encoding="utf-8")
    done = subprocess.run(
        [OPENSCAD, "-o", str(picture), "--render", f"--imgsize={size[0]},{size[1]}",
         "--colorscheme=Tomorrow", f"--projection={projection}",
         f"--camera={camera}", "-D", 'part="view"', str(source)],
        capture_output=True, text=True)
    if done.returncode or not picture.exists():
        raise SystemExit(done.stderr[-2000:])
    image = Image.open(picture).convert("RGB")
    ground = Image.new("RGB", image.size, image.getpixel((2, 2)))
    box = ImageChops.difference(image, ground).point(
        lambda v: 255 if v > 4 else 0).getbbox()
    image = image.crop(box)
    framed = Image.new("RGB", (image.width + 40, image.height + 40), ground.getpixel((0, 0)))
    framed.paste(image, (20, 20))
    return framed


def font(size, bold=False):
    return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)


def compose(path, title, pictures, notes):
    """notes: (swatch colour or None, text)."""
    width = 1800
    pictures = [p.resize((width, round(p.height * width / p.width)), Image.LANCZOS)
                for p in pictures]
    height = 100 + sum(p.height + 20 for p in pictures) + 54 * len(notes) + 30
    canvas = Image.new("RGB", (width, height), pictures[0].getpixel((1, 1)))
    d = ImageDraw.Draw(canvas)
    d.text((40, 50), title, font=font(48, True), fill="black", anchor="lm")
    y = 100
    for p in pictures:
        canvas.paste(p, (0, y))
        y += p.height + 20
    for colour, text in notes:
        if colour:
            d.rectangle([40, y + 6, 100, y + 44], fill=colour, outline="black")
        d.text((124 if colour else 40, y + 25), text, font=font(34), fill="black",
               anchor="lm")
        y += 54
    canvas.save(path)
    print(path.name)


VIEW = "27,1,0,42,0,14,150"         # from the front, a little to the left


def main():
    RENDERS.mkdir(exist_ok=True)
    compose(RENDERS / "matrix_depths.png", "2 x 2 test board: how deep each cut is",
            [render(False, VIEW, (2000, 1400))],
            [(colour, f"{depth:g} mm: {what}" if depth else what)
             for colour, depth, what in DEPTHS]
            + [(None, f"The board is {BOARD_T:g} mm thick. Colours are for this "
                      "picture only.")])
    compose(RENDERS / "matrix_wired.png", "2 x 2 test board, wired",
            [render(True, VIEW, (2000, 1400)),
             render(True, "27,-1.25,0,0,0,0,150", (2000, 1500), "o")],
            [(COLOURS["C6"], "C6 column wire (laid first, passes under R0)"),
             (COLOURS["C7"], "C7 column wire"),
             (COLOURS["R0"], "R0 row wire"),
             (COLOURS["R1"], "R1 row wire"),
             ("#e8601c", "1N4148 diode: orange glass, black band towards the row wire"),
             ("#232326", "hotswap socket, silver contacts showing"),
             (None, "Grey blobs are solder. The empty lanes are for the other wires "
                    "of the real half.")])


if __name__ == "__main__":
    main()
