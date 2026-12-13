"""Build the assembly animation: export every part in the finished frame, pack
the meshes and write renders/assembly.html from scripts/assembly_template.html.

usage: python scripts/assembly.py          export, pack, write the page
       python scripts/assembly.py pack     pack the page again from the last export
"""
import base64
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import trimesh

import build
import wiring as W
from paths import RENDERS, SCRIPTS

PARTS = ["top_left", "top_right", "top_center", "lid", "board_left", "board_right",
         "sockets", "switch_body", "switch_tops", "stems", "pins", "stabs",
         "feather", "feather_metal", "feather_jst", "battery", "battery_red",
         "battery_black", "battery_jst", "oled_pcb", "oled_glass", "touchpad",
         "diodes", "diode_bands", "wires_cols", "wires_r0", "wires_r1", "wires_r2",
         "lid_screws", "board_screws", "caps", "legends"]
CACHE = Path(tempfile.gettempdir()) / "steno_assembly"
RIGHT_ROW_PINS = {}   # a study where the right half has rows of its own: net -> pin
DEFINES = []          # extra -D settings for the OpenSCAD runs (the design studies set them)
W_EDGE = float(re.search(r"board_inner\s*=\s*([\d.]+)",
                         (SCRIPTS / "tent.scad").read_text(encoding="utf-8")).group(1))


def export(name):
    out = CACHE / f"{name}.stl"
    command = [build.OPENSCAD, "-o", str(out), "-D", f'part="asm_{name}"']
    for define in DEFINES:
        command += ["-D", define]
    done = subprocess.run(command + ["tent.scad"], cwd=SCRIPTS, capture_output=True, text=True)
    failed = done.returncode != 0 or not out.exists()
    return name, failed, (done.stderr.strip().splitlines() or [""])[-1]


def pack(name):
    mesh = trimesh.load(CACHE / f"{name}.stl")
    mesh.merge_vertices()
    return {"v": base64.b64encode(mesh.vertices.astype("<f4").tobytes()).decode(),
            "i": base64.b64encode(mesh.faces.astype("<u4").tobytes()).decode(),
            "n": len(mesh.faces)}


def constants():
    """peak, ridge, tilt, board_z, board_top, wire height, from tent.scad's echo."""
    command = [build.OPENSCAD, "-o", str(CACHE / "probe.stl"), "-D", 'part="asm_pins"']
    for define in DEFINES:
        command += ["-D", define]
    done = subprocess.run(command + ["tent.scad"], cwd=SCRIPTS, capture_output=True, text=True)
    text = done.stdout + done.stderr
    found = re.search(r"asm = \[([^\]]*)\]", text)
    return [float(v) for v in found.group(1).split(",")]


def tails():
    """Where each wire leaves its board, and the Feather pin it belongs to."""
    peak, ridge, tilt, board_z, board_top, wire_z = constants()
    nets = {}
    for side, net, points, _, _ in W.plate_grooves()[0]:
        nets.setdefault((side, net), []).append(points)
    out = []
    for (side, net), lines in sorted(nets.items()):
        edge = side * W_EDGE                            # where the board ends
        crossings = [a[1] + (edge - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
                     for line in lines for a, b in zip(line, line[1:])
                     if (a[0] - edge) * (b[0] - edge) < 0]
        assert len(crossings) == 1, (side, net, crossings)
        x, y = edge, crossings[0]
        a = math.radians(side * tilt)
        local = x - side * ridge
        world = [side * ridge + local * math.cos(a) + wire_z * math.sin(a), y,
                 peak - local * math.sin(a) + wire_z * math.cos(a)]
        label = (RIGHT_ROW_PINS[net] if side > 0 and net in RIGHT_ROW_PINS
                 else W.PINS[net][0])
        if label in W.LEFT_HEADER:
            index, header, first = W.LEFT_HEADER.index(label), -1, W.LEFT_FIRST
        else:
            index, header, first = W.RIGHT_HEADER.index(label), 1, W.RIGHT_FIRST
        pin = [header * W.HEADER_X, board_top - first - index * W.PITCH, board_z + 6.4]
        out.append({"net": net, "side": side, "pin": label, "header": header,
                    "e": [round(v, 2) for v in world], "p": [round(v, 2) for v in pin]})
    return out


def blocks():
    """The plug-in blocks: the header side and the y of each pin they cover."""
    out = []
    for header, labels in W.BLOCKS:
        names, first = ((W.LEFT_HEADER, W.LEFT_FIRST) if header < 0
                        else (W.RIGHT_HEADER, W.RIGHT_FIRST))
        _, _, _, _, board_top, _ = constants()
        out.append({"h": header, "y": [round(board_top - first - names.index(l) * W.PITCH, 2)
                                       for l in labels], "pins": labels})
    return out


def channel():
    """Lid floor height and the y of the three lanes (R2, R1, R0), from tent.scad."""
    text = (SCRIPTS / "tent.scad").read_text(encoding="utf-8")

    def value(name):
        return float(re.search(rf"^{name}\s*=\s*([-\d.]+)", text, re.M).group(1))

    pitch = value("channel_lane") + value("channel_wall")
    return {"z": value("lid") + 0.45, "lanes": [round(value("channel_y") - pitch / 2 - k * pitch, 2)
                                                 for k in range(3)]}


def aux():
    """Feather pins for the screen and touchpad wires, and where those modules end."""
    peak, ridge, tilt, board_z, board_top, wire_z = constants()
    data = (SCRIPTS / "tent_data.scad").read_text(encoding="utf-8")

    def number(name, index=None):
        found = re.search(rf"^{name}\s*=\s*\[?([^;\]]*)", data, re.M).group(1)
        values = [float(v) for v in found.split(",")]
        return values[index] if index is not None else values[0]

    pins = {}
    roles = {"3V": "3V", "GND": "GND", "RDY": W.PINS["TP RDY"][0],
             "NRST": W.PINS["TP NRST"][0], "SDA": W.PINS["SDA"][0], "SCL": W.PINS["SCL"][0]}
    for role, label in roles.items():
        if label in W.LEFT_HEADER:
            index, header, first = W.LEFT_HEADER.index(label), -1, W.LEFT_FIRST
        else:
            index, header, first = W.RIGHT_HEADER.index(label), 1, W.RIGHT_FIRST
        pins[role] = {"h": header, "p": [header * W.HEADER_X,
                      round(board_top - first - index * W.PITCH, 2), board_z + 7.2]}
    return {"pins": pins,
            "oled_end": round(number("oled_y") - number("oled_size", 1) / 2, 2),
            "pad_edge": round(number("touchpad_y") + number("touchpad_size", 1) / 2, 2),
            "peak": peak, "blocks": blocks(), "channel": channel()}


def page(parts, variant=None):
    """The viewer page for the parts in CACHE."""
    data = {name: pack(name) for name in parts}
    text = (SCRIPTS / "assembly_template.html").read_text(encoding="utf-8")
    text = text.replace("/*PARTS*/", "const PARTS = " + json.dumps(data) + ";\n"
                        "const TAILS = " + json.dumps(tails()) + ";\n"
                        "const AUX = " + json.dumps(aux()) + ";\n"
                        "const VARIANT = " + json.dumps(variant or {}) + ";")
    return text, sum(p["n"] for p in data.values())


def main():
    CACHE.mkdir(exist_ok=True)
    if "pack" not in sys.argv[1:]:
        with ThreadPoolExecutor(8) as pool:
            for name, failed, note in pool.map(export, PARTS):
                print(f"{'FAILED' if failed else 'ok':7}{name:12}{'' if not failed else note}")
    text, triangles = page(PARTS)
    RENDERS.mkdir(exist_ok=True)
    target = RENDERS / "assembly.html"
    target.write_text(text, encoding="utf-8")
    print(f"{target}: {target.stat().st_size / 1e6:.1f} MB,", triangles, "triangles")


if __name__ == "__main__":
    main()
