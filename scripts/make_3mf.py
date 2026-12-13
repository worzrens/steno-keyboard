"""Pack the STL files into a slicer project with one group of parts per plate.

usage: python scripts/make_3mf.py   writes steno-keyboard.3mf
(run build.py first)

Print, filament and printer settings already saved in that file are kept;
`--fresh` replaces them with the ones set here.

Bambu Studio's command line writes the file (set BAMBU_STUDIO if it is not in
the default folder). The project then asks for the OrcaSlicer user printer
preset named in PRINTER, on the plate named in BED_PLATE: P1S, 0.4 mm nozzle,
0.20 mm layers, Bambu PLA Basic.
"""
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from paths import ROOT, STLS

OUTPUT = ROOT / "steno-keyboard.3mf"
BAMBU = Path(os.environ.get("BAMBU_STUDIO")
             or r"C:\Program Files\Bambu Studio\bambu-studio.exe")
PROFILES = BAMBU.parent / "resources" / "profiles" / "BBL"
MACHINE = PROFILES / "machine" / "Bambu Lab P1S 0.4 nozzle.json"
PROCESS = PROFILES / "process" / "0.20mm Standard @BBL X1C.json"
FILAMENT = PROFILES / "filament" / "Bambu PLA Basic @BBL X1C.json"

# the user's own printer preset and plate in OrcaSlicer
PRINTER = "Bambu Lab P1S"
BED_PLATE = "High Temp Plate"  # smooth PEI
ORCA_USER = Path(os.environ.get("APPDATA", "")) / "OrcaSlicer" / "user"
ORCA_FILAMENT = "Bambu PLA Basic @BBL P1S 0.4 nozzle"

NO_BRIM = {"brim_type": "no_brim"}  # the lid nearly fills the bed
# only the centre piece has an overhang: its two ledges, on the hidden side
LEDGE_SUPPORT = {"enable_support": "1", "support_type": "normal(auto)"}
# the low ridges between wire lanes are narrower than a line: the usual wall
# generator leaves them out altogether
THIN_RIDGES = {"wall_generator": "arachne"}
FILAMENT_COLOURS = ["#FFFFFF", "#111111"]  # 1: white, 2: black legends
# parts made of several STL files that share one position: (file, filament)
COMBINED = {"keycaps": [("keycaps_body", 1), ("keycaps_legend", 2)]}
# plate name -> parts: (STL name, centre x, centre y, turn in degrees, settings)
PLATES = [
    ("1 Test coupons", [("coupon_plate", 128, 105, 0, {}),
                        ("coupon_board", 128, 152, 0, {}),
                        ("keycaps_pair_test", 190, 128, 0, {}),
                        ("keycaps_fit_test", 128, 195, 0, NO_BRIM)]),
    ("2 Socket boards", [("board_left", 65.3, 128, 0, THIN_RIDGES),
                         ("board_right", 180.1, 128, 0, THIN_RIDGES)]),
    ("3 Lid", [("lid", 128, 128, 0, NO_BRIM)]),
    ("4 Top, key side down", [("top_left", 61.8, 128, 0, {}),
                              ("top_right", 185.8, 128, 0, {}),
                              ("top_center", 128, 222, 90, LEDGE_SUPPORT)]),
    ("5 Keycaps, white and black", [("keycaps", 128, 112, 0, NO_BRIM)]),
    ("6 Matrix test, 2 x 2", [("matrix_plate", 128, 100, 0, {}),
                              ("matrix_board", 128, 156, 0, THIN_RIDGES)]),
]


def read_stl(path):
    data = path.read_bytes()
    if data[:5] == b"solid" and b"vertex" in data[:600]:
        points = [tuple(float(c) for c in m) for m in
                  re.findall(rb"vertex (\S+) (\S+) (\S+)", data)]
    else:
        points = []
        for i in range(struct.unpack_from("<I", data, 80)[0]):
            values = struct.unpack_from("<12f", data, 84 + 50 * i)
            points += [values[j:j + 3] for j in (3, 6, 9)]
    return points


def write_centred(points, path, turn=0, shift=None):
    """Binary STL with its footprint centred on 0, 0 and its base at z = 0.

    Pass the returned shift on to keep further files in the same place.
    """
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    points = [(p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]) for p in points]
    lo = [min(axis) for axis in zip(*points)]
    hi = [max(axis) for axis in zip(*points)]
    shift = shift or ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
    with open(path, "wb") as f:
        f.write(bytes(80) + struct.pack("<I", len(points) // 3))
        for i in range(0, len(points), 3):
            moved = [p[k] - shift[k] for p in points[i:i + 3] for k in range(3)]
            f.write(struct.pack("<12fH", 0, 0, 0, *moved, 0))
    return [h - l for l, h in zip(lo, hi)], shift


def flatten(path):
    """A preset with everything it inherits or includes merged in.

    The command line does not follow those references itself: without this the
    project gets a default 200 mm bed instead of the P1S bed.
    """
    preset = json.loads(path.read_text(encoding="utf-8"))
    names = [preset.get("inherits"), *preset.get("include", [])]
    merged = {}
    for name in filter(None, names):
        merged.update(flatten(path.parent / f"{name}.json"))
    merged.update(preset)
    merged.pop("include", None)
    return merged


def run(arguments, folder):
    done = subprocess.run([str(BAMBU), *arguments], cwd=folder,
                          capture_output=True, text=True, errors="replace", timeout=600)
    if done.returncode:
        tail = "\n".join((done.stdout + done.stderr).splitlines()[-25:])
        raise SystemExit(f"Bambu Studio failed ({done.returncode}):\n{tail}")


def user_preset_parent():
    """The system preset that the user's printer preset is based on."""
    found = sorted(ORCA_USER.glob(f"*/machine/{PRINTER}.json"),
                   key=lambda p: p.stat().st_mtime)
    if not found:
        raise SystemExit(f"no OrcaSlicer printer preset named {PRINTER!r}")
    return json.loads(found[-1].read_text(encoding="utf-8"))["inherits"]


SETTINGS = "Metadata/project_settings.config"


def saved_settings():
    """The settings in the existing project, as the slicer last saved them."""
    if "--fresh" in sys.argv or not OUTPUT.exists():
        return None
    with zipfile.ZipFile(OUTPUT) as old:
        return old.read(SETTINGS) if SETTINGS in old.namelist() else None


def tidy(source, target):
    """Name objects after their parts and move print settings onto the object.

    The command line writes 'assemble_N' names and files brim and support
    settings under the mesh, while they are settings of the whole object.
    """
    parts = {f"assemble_{n}": part for n, part in enumerate(
        (part for _, plate in PLATES for part, *_ in plate), 1)}
    saved = saved_settings()        # read before the file is written over
    parent = user_preset_parent()
    moved = {"brim_type", "enable_support", "support_type", "wall_generator"}
    with zipfile.ZipFile(source) as old,             zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as new:
        for item in old.infolist():
            data = old.read(item.filename)
            if item.filename == "Metadata/model_settings.config":
                root = ET.fromstring(data)
                for obj in root.findall("object"):
                    for meta in obj.findall("metadata"):
                        if meta.get("value") in parts:
                            meta.set("value", parts[meta.get("value")])
                    for mesh in obj.findall("part"):
                        for meta in mesh.findall("metadata"):
                            if meta.get("key") in moved:
                                mesh.remove(meta)
                                obj.insert(1, meta)
                data = ET.tostring(root, encoding="UTF-8", xml_declaration=True)
            if item.filename == SETTINGS and saved:
                data = saved
            elif item.filename == SETTINGS:
                config = json.loads(data)
                config["printer_settings_id"] = PRINTER
                count = len(FILAMENT_COLOURS)
                config["filament_settings_id"] = [ORCA_FILAMENT] * count
                config["filament_colour"] = FILAMENT_COLOURS
                # purge from one colour to the other (rows: from white, from black)
                config["flush_volumes_matrix"] = ["0", "150", "450", "0"]
                config["flush_volumes_vector"] = ["140"] * (2 * count)
                config["curr_bed_type"] = BED_PLATE
                # process, filament, printer: what each preset is based on
                config["inherits_group"] = [""] * (count + 1) + [parent]
                data = json.dumps(config, indent=4).encode("utf-8")
            new.writestr(item, data)


def main():
    for needed in (BAMBU, MACHINE, PROCESS, FILAMENT):
        if not needed.exists():
            raise SystemExit(f"not found: {needed}")
    work = Path(tempfile.mkdtemp(prefix="steno_3mf_"))
    plates = []
    index = 0
    for name, parts in PLATES:
        objects = []
        for part, x, y, turn, settings in parts:
            index += 1
            shift = None
            for file, filament in COMBINED.get(part, [(part, 1)]):
                copy = work / f"{file}.stl"
                size, shift = write_centred(
                    read_stl(STLS / f"{file}.stl"), copy, turn, shift)
                print(f"{name:28s} {file:15s} %.1f x %.1f x %.1f mm" % tuple(size))
                entry = {"path": str(copy), "count": 1, "filaments": [filament],
                         "assemble_index": [index],
                         "pos_x": [x], "pos_y": [y], "pos_z": [0]}
                if settings:
                    entry["print_params"] = settings
                objects.append(entry)
        plates.append({"plate_name": name, "need_arrange": False, "objects": objects})
    listing = work / "plates.json"
    listing.write_text(json.dumps({"plates": plates}, indent=1), encoding="utf-8")

    presets = {}
    for role, source in (("machine", MACHINE), ("process", PROCESS),
                         ("filament", FILAMENT)):
        presets[role] = work / f"{role}.json"
        preset = {**flatten(source), "from": "system"}
        presets[role].write_text(json.dumps(preset), encoding="utf-8")

    run(["--load-settings", f"{presets['machine']};{presets['process']}",
         "--load-filaments", ";".join([str(presets["filament"])] * len(FILAMENT_COLOURS)),
         "--load-assemble-list", str(listing),
         "--outputdir", str(work), "--export-3mf", OUTPUT.name], work)
    tidy(work / OUTPUT.name, OUTPUT)
    print(f"wrote {OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
