"""Writes the wiring tester: a CircuitPython program that scans the matrix and names every key.

It runs on the Feather without ZMK, so it tests the wiring and nothing else. Row and
column pins come from wiring.py, key names from firmware.py.

It also writes tester.html: the keys as designed, each with its id, lit as it is pressed.
Open it in Chrome or Edge, press Connect and pick the Feather's serial port. With the ZMK
firmware instead, no connection is needed: the page lights keys from the typed letters.

usage: python scripts/matrix_test.py    writes firmware/matrix_test/code.py and tester.html
"""
import html
import json
import re

import firmware as F
import layout as L
import wiring as W
from paths import ROOT

OUT = ROOT / "firmware" / "matrix_test" / "code.py"
PAGE = OUT.with_name("tester.html")

# CircuitPython names of the Feather's pins, by silk label
CP = {"A0": "A0", "A1": "A1", "A2": "A2", "A3": "A3", "A4": "A4", "MI": "MISO", "RX": "RX",
      "TX": "TX", "5": "D5", "6": "D6", "9": "D9", "10": "D10", "11": "D11", "12": "D12",
      "13": "D13", "SCL": "SCL", "SDA": "SDA"}


ZMK_KEYS = {"SEMI": "Semicolon", "LBKT": "BracketLeft", "SQT": "Quote"}


def page():
    """tester.html: key outlines from layout.py, ids from the matrix, input from serial or keyboard."""
    shapes = L.keys_at(L.HALF_OFFSET)          # left half first, then right: the order of F.LEFT, F.RIGHT
    n_left = len(L.LEFT_THUMBS) + sum(len(c) for c in L.LEFT)
    halves = ["L"] * n_left + ["R"] * (len(shapes) - n_left)
    cells = {(h, lab): (r, c) for h, lab, r, c in F.keys()}
    xs = [x for k in shapes for x, _ in L.cap_shape(k)]
    ys = [-y for k in shapes for _, y in L.cap_shape(k)]
    x0, y0, x1, y1 = min(xs) - 5, min(ys) - 5, max(xs) + 5, max(ys) + 5
    out, keymap = [], {}
    for key, half in zip(shapes, halves):
        label = key["legend"]
        r, c = cells[(half, label)]
        pts = " ".join(f"{x:.2f},{-y:.2f}" for x, y in L.cap_shape(key))
        cx, cy = key["pos"]
        out.append(f'<g class="key" id="k{r}_{c}"><polygon points="{pts}"/>'
                   f'<text class="big" x="{cx:.2f}" y="{-cy - 0.5:.2f}">{html.escape(label)}</text>'
                   f'<text class="id" x="{cx:.2f}" y="{-cy + 5.5:.2f}">R{r} C{c}</text></g>')
        steno = F.STENO[half].get(label, "")
        m = re.fullmatch(r"&kp (\w+)", steno)
        if m:
            code = m.group(1)
            keymap.setdefault(ZMK_KEYS.get(code) or f"Key{code}", []).append(f"{r}_{c}")
        elif steno == "&steno_s":      # the tall S sends Q and A together
            keymap.setdefault("KeyQ", []).append(f"{r}_{c}")
            keymap.setdefault("KeyA", []).append(f"{r}_{c}")
    PAGE.write_text(TEMPLATE.replace("@VIEWBOX@", f"{x0:.1f} {y0:.1f} {x1 - x0:.1f} {y1 - y0:.1f}")
                    .replace("@KEYS@", "\n".join(out))
                    .replace("@KEYMAP@", json.dumps(keymap))
                    .replace("@TOTAL@", str(len(out))), encoding="utf-8", newline="\n")
    print(f"wrote {PAGE.relative_to(ROOT)}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Steno matrix tester</title>
<style>
body{font:15px system-ui,sans-serif;margin:16px;background:#14161a;color:#ddd}
button{font:inherit;padding:6px 14px;margin-right:8px}
#status{margin:0 0 8px}svg{width:100%;max-width:1100px;display:block}
.key polygon{fill:#262a31;stroke:#6b7480;stroke-width:.6}
.key text{fill:#e8e8e8;text-anchor:middle;font-family:system-ui,sans-serif}
.key .big{font-size:7px;font-weight:600}.key .id{font-size:3.4px;fill:#9aa3ad}
.key.seen polygon{fill:#1f6b3a;stroke:#4cc577}
.key.down polygon{fill:#f2c230;stroke:#fff}.key.down text{fill:#111}
#log{white-space:pre;font:12px monospace;color:#c88;min-height:3em}
</style></head><body>
<p><button id="connect">Connect Feather (serial)</button><button id="reset">Reset</button>
<span id="status"></span></p>
<svg viewBox="@VIEWBOX@">
@KEYS@
</svg>
<div id="log"></div>
<script>
const TOTAL=@TOTAL@, KEYMAP=@KEYMAP@, seen=new Set();
const $=id=>document.getElementById(id), log=$('log');
function status(){const n=seen.size;$('status').textContent=n+' / '+TOTAL+' keys seen'+(n==TOTAL?'  -  ALL KEYS OK':'');}
function press(id,down){const el=$('k'+id);if(!el)return false;el.classList.toggle('down',down);
  if(down){el.classList.add('seen');seen.add(id);status();}return true;}
$('reset').onclick=()=>{seen.clear();document.querySelectorAll('.key').forEach(k=>k.classList.remove('seen','down'));log.textContent='';status();};
// ZMK firmware: the keys arrive as typed letters
addEventListener('keydown',e=>{const ids=KEYMAP[e.code];if(ids){ids.forEach(i=>press(i,true));e.preventDefault();}});
addEventListener('keyup',e=>{const ids=KEYMAP[e.code];if(ids)ids.forEach(i=>press(i,false));});
// tester program: lines "DOWN r c" / "UP r c" over USB serial
$('connect').onclick=async()=>{
  if(!navigator.serial){log.textContent='Web Serial needs Chrome or Edge.';return;}
  try{const port=await navigator.serial.requestPort();await port.open({baudRate:115200});
    $('connect').textContent='Connected';
    const reader=port.readable.pipeThrough(new TextDecoderStream()).getReader();let buf='';
    for(;;){const {value,done}=await reader.read();if(done)break;buf+=value;const lines=buf.split(/\r?\n/);buf=lines.pop();
      for(const l of lines){const m=l.match(/^(DOWN|UP) (\d+) (\d+)/);
        if(m){if(!press(m[2]+'_'+m[3],m[1]=='DOWN'))log.textContent='No key at R'+m[2]+' C'+m[3]+': short or reversed diode\n'+log.textContent;}
        else if(l.startsWith('WRONG'))log.textContent=l+'\n'+log.textContent;}}
  }catch(err){log.textContent=String(err);}};
status();
</script></body></html>
"""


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
'''
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(src, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(names)} keys")
    page()


if __name__ == "__main__":
    main()
