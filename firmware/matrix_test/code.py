# Written by scripts/matrix_test.py, do not edit.
# Wiring tester for the Feather nRF52840. Copy it to the CIRCUITPY drive as code.py, open the
# serial console (Mu, Thonny or `python -m serial.tools.miniterm`) and press the keys one at a time.
import time

import board
import digitalio

ROWS = [board.MISO, board.RX, board.TX, board.D5, board.SCL, board.SDA]
COLS = [board.A0, board.A1, board.A2, board.A3, board.A4, board.D6, board.D9, board.D10, board.D11, board.D12, board.D13]
ROW_NAMES = ['R0', 'R1', 'R2', 'R3', 'R4', 'R5']
COL_NAMES = ['C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10']
KEYS = {
    (0, 1): 'left T  [R0 C1]',
    (0, 2): 'left P  [R0 C2]',
    (0, 3): 'left H  [R0 C3]',
    (1, 0): 'left S  [R1 C0]',
    (1, 1): 'left K  [R1 C1]',
    (1, 2): 'left W  [R1 C2]',
    (1, 3): 'left R  [R1 C3]',
    (1, 4): 'left *  [R1 C4]',
    (2, 2): 'left #  [R2 C2]',
    (2, 3): 'left A  [R2 C3]',
    (2, 4): 'left O  [R2 C4]',
    (3, 6): 'right F  [R3 C6]',
    (3, 7): 'right P  [R3 C7]',
    (3, 8): 'right L  [R3 C8]',
    (3, 9): 'right T  [R3 C9]',
    (3, 10): 'right D  [R3 C10]',
    (4, 5): 'right *  [R4 C5]',
    (4, 6): 'right R  [R4 C6]',
    (4, 7): 'right B  [R4 C7]',
    (4, 8): 'right G  [R4 C8]',
    (4, 9): 'right S  [R4 C9]',
    (4, 10): 'right Z  [R4 C10]',
    (5, 5): 'right E  [R5 C5]',
    (5, 6): 'right U  [R5 C6]',
    (5, 7): 'right #  [R5 C7]',
}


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
    for cell in sorted(last - now):
        print("UP %d %d" % cell)
    for cell in sorted(now - last):
        print("DOWN %d %d" % cell)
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
