"""Render the tented case in parallel and report anything wrong.

usage: python build.py            parts and all fit checks
       python build.py coupon     only the test pieces
       python build.py parts      STL files, no checks
       python build.py check      fit checks only

Set OPENSCAD to use another OpenSCAD program.
"""
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from paths import SCRIPTS as HERE, STLS
INSTALLS = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "OpenSCAD"
# a development build renders with the much faster Manifold engine; use it if present
SNAPSHOTS = sorted(INSTALLS.glob("snapshot-*/*/openscad.com"))
OPENSCAD = os.environ.get("OPENSCAD") or str(
    SNAPSHOTS[-1] if SNAPSHOTS else INSTALLS / "openscad-2021.01" / "openscad.com")
COUPONS = ["coupon_plate", "coupon_board"]
COUPONS += ["matrix_plate", "matrix_board"]
PARTS = COUPONS + ["top_left", "top_right", "top_center", "lid",
                   "board_left", "board_right"]
PAIRS = range(1, 22)


def render(job):
    name, output, defines = job
    command = [OPENSCAD, "-o", str(output)]
    for define in defines:
        command += ["-D", define]
    source = "keycaps.scad" if name.startswith("keycaps") else "tent.scad"
    start = time.time()
    done = subprocess.run(command + [source], cwd=HERE, capture_output=True, text=True)
    # OpenSCAD still finds the system fonts when it prints this
    log = (done.stdout + done.stderr).replace(
        "Fontconfig error: Cannot load default config file: File not found", "")
    errors = re.findall(r"^.*(?:ERROR|WARNING).*$", log, re.M)
    empty = "top level object is empty" in log
    if name.startswith("pair"):
        ok = empty and not errors
        note = "clear" if ok else "OVERLAP" if not errors else errors[0]
    else:
        ok = done.returncode == 0 and not errors
        note = "ok" if ok else (errors or ["failed"])[0]
    return name, ok, note, time.time() - start


def main(what):
    jobs = []
    stl = STLS
    stl.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="steno_check_"))
    if what in ("all", "parts", "coupon"):
        names = COUPONS if what == "coupon" else PARTS
        jobs += [(n, stl / f"{n}.stl", [f'part="{n}"']) for n in names]
        jobs += [(f"keycaps_{n}", stl / f"keycaps_{n}.stl", [f'part="{n}"'])
                 for n in ("pair_test", "fit_test")]
        if what != "coupon":
            jobs += [(f"keycaps_{n}", stl / f"keycaps_{n}.stl", [f'part="plate_{n}"'])
                     for n in ("body", "legend")]
    if what in ("all", "check"):
        jobs += [(f"pair {n}", scratch / f"pair{n}.stl",
                  ['part="check_parts"', f"pair={n}"]) for n in PAIRS]
    if not jobs:
        raise SystemExit(__doc__)
    start = time.time()
    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, (os.cpu_count() or 4) - 2)) as pool:
        for name, ok, note, seconds in pool.map(render, jobs):
            failed += not ok
            print(f"{name:14s} {seconds:6.1f} s  {note}", flush=True)
    print(f"{len(jobs)} jobs, {failed} failed, {time.time() - start:.0f} s in total")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "all"))
