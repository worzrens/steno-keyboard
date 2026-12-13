"""Writes the wiring tester: a CircuitPython program that scans the matrix and names every key.

It runs on the Feather without ZMK, so it tests the wiring and nothing else. Row and
column pins come from wiring.py, key names from firmware.py.

usage: python scripts/matrix_test.py    writes firmware/matrix_test/code.py
"""
import firmware as F
import wiring as W
from paths import ROOT

OUT = ROOT / "firmware" / "matrix_test" / "code.py"

# CircuitPython names of the Feather's pins, by silk label
CP = {"A0": "A0", "A1": "A1", "A2": "A2", "A3": "A3", "A4": "A4", "MI": "MISO", "RX": "RX",
      "TX": "TX", "5": "D5", "6": "D6", "9": "D9", "10": "D10", "11": "D11", "12": "D12",
      "13": "D13", "SCL": "SCL", "SDA": "SDA"}


def main():
    rows = [f"R{i}" for i in range(6)]
    cols = [f"C{i}" for i in range(11)]
    pin = lambda net: f"board.{CP[W.PINS[net][0]]}"
    names = {}
    seen = {}
    for half, label, row, col in F.keys():
        side = "left" if half == "L" else "right"
        n = seen[(side, label)] = seen.get((side, label), 0) + 1
        names[(row, col)] = f"{side} {label}" + ("" if n == 1 else f" ({n})")
    # the same letter twice in one half (R, P, T, S, #, *) gets its position as well
    for key, name in list(names.items()):
        names[key] = f"{name}  [{rows[key[0]]} {cols[key[1]]}]"
    src = f'''# Written by scripts/matrix_test.py, do not edit.
# Wiring tester for the Feather nRF52840. Copy it to the CIRCUITPY drive as code.py, open the
# serial console (Mu, Thonny or `python -m serial.tools.miniterm`) and press the keys one at a time.
import time

import board
import digitalio

ROWS = [{", ".join(pin(r) for r in rows)}]
COLS = [{", ".join(pin(c) for c in cols)}]
ROW_NAMES = {rows!r}
COL_NAMES = {cols!r}
KEYS = {{
{chr(10).join(f"    ({r}, {c}): {n!r}," for (r, c), n in sorted(names.items()))}
}}


def out(pin):
    p = digitalio.DigitalInOut(pin)
    p.direction = digitalio.Direction.OUTPUT
    p.value = False
    return p


def inp(pin):
    p = digitalio.DigitalInOut(pin)
    p.direction = digitalio.Direction.INPUT
    p.pull = digitalio.Pull.DOWN
    return p


cols = [out(p) for p in COLS]
rows = [inp(p) for p in ROWS]


def scan():
    """Set of (row, col) that conduct. A column is driven high, a row that sees it is a hit."""
    hit = set()
    for c, col in enumerate(cols):
        col.value = True
        time.sleep(0.0005)
        for r, row in enumerate(rows):
            if row.value:
                hit.add((r, c))
        col.value = False
    return hit


print("Matrix tester: press each key once. Ctrl+C then Ctrl+D to restart.")
print("%d keys expected. Keys not yet seen: all." % len(KEYS))
seen = set()
last = set()
while True:
    now = scan()
    for cell in sorted(now - last):
        if cell in KEYS:
            seen.add(cell)
            print("OK    %-28s %d/%d" % (KEYS[cell], len(seen), len(KEYS)))
        else:
            print("WRONG %s %s conduct but no key is there: short, or the diode is the wrong way round"
                  % (ROW_NAMES[cell[0]], COL_NAMES[cell[1]]))
    if len(now) > 1:
        print("      %d at once: %s" % (len(now), ", ".join(KEYS.get(c, "?") for c in sorted(now))))
    if now - last and len(seen) == len(KEYS):
        print("ALL %d KEYS SEEN. The wiring is good." % len(KEYS))
    last = now
    time.sleep(0.01)
'''
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(src, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(names)} keys")


if __name__ == "__main__":
    main()
