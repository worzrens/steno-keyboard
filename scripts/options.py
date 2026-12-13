"""Design studies for the assembly viewer: the same keyboard with two changes tried.

usage: python scripts/options.py     writes renders/options/option_cells.html
                                     (open it next to assembly.html)

  cells  two 18650 cells in a tray instead of the 902040 pouch (taller ridge)

The rows-per-half study is now the design itself (SEPARATE_ROWS in wiring.py).
"""
import shutil
from pathlib import Path

import assembly as A
import wiring as W
from paths import RENDERS

OUT = RENDERS / "options"


def prepare(name, defines, parts_to_export, extra=()):
    """A cache with the default parts, and the given ones exported again."""
    cache = A.CACHE.parent / f"steno_option_{name}"
    cache.mkdir(exist_ok=True)
    for stl in A.CACHE.glob("*.stl"):
        shutil.copy(stl, cache / stl.name)
    A.CACHE, A.DEFINES = cache, list(defines)
    for part in list(parts_to_export) + list(extra):
        _, failed, note = A.export(part)
        assert not failed, (part, note)
    return cache


def write(name, parts, variant):
    text, triangles = A.page(parts, variant)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"option_{name}.html"
    target.write_text(text, encoding="utf-8")
    print(f"{target}: {target.stat().st_size / 1e6:.1f} MB, {triangles} triangles")


def cells():
    prepare("cells", ["cell_h=19.8"], A.PARTS, ["cells", "cells_holder"])
    write("cells", A.PARTS + ["cells", "cells_holder"],
          {"name": "two 18650", "hide": ["battery", "battery_red", "battery_black", "battery_jst"]})


if __name__ == "__main__":
    A.CACHE.mkdir(exist_ok=True)
    cells()
