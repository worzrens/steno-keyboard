# Steno keyboard

A wireless, tented ("prism") steno keyboard: 3D-printed case and keycaps,
hand-wired Kailh hotswap sockets, ZMK firmware. Built for MX switches now; the
Kailh Choc low-profile version is one setting away.

## Switch type

Everything that depends on the switch (plate, socket pockets, heights, wire
grooves, keycap stems) is in `scripts/switches.py`. To change it, set `TYPE` there to
`"mx"` or `"choc"`, then regenerate:

```powershell
python scripts/tent.py 6
python scripts/keycaps.py
python scripts/build.py
python scripts/wiring_doc.py
python scripts/make_3mf.py
```

The files in `stls/` and `wiring/` and the slicer project follow the last run.

![Finished look](renders/render.png)

![Exploded view](renders/hotswap_preview.png)

## Design

- Layout: one tall `S`, a tall `*` on each half, three thumb keys a side:
  `# A O` / `E U #`. Bottom-row caps are 3 mm longer and, like the thumb caps,
  round at the lower end; the case edge follows those curves.
- 25 MX switches on 25 keys. Each tall `S` and `*` cap sits on one switch with a
  2u plate-mount stabiliser (`tall="stab"` in `switches.py`). `"pair"` puts them
  on two switches in parallel instead, as the Choc version does.
- MX switches go in with their two metal pins towards you. The three tall keys'
  switches go the other way, pins away from you.
- Clip each stabiliser into the plate before the switches, its wire on the side
  of the neighbouring letter keys.
- Halves angled 25 degrees apart and sloped 6 degrees down from a flat centre.
- Centre stack: Li-Po battery, Adafruit Feather nRF52840 Express, 0.91" SSD1306 OLED.
- The screen at the back and the touchpad at the front stand out between notches.
- Footprint 246.0 x 112.6 mm; case 23.4 mm high at the centre, about 10.6 mm at
  the outer edges (top of plate). Keycaps add 12.4 mm above the plate. Prints on
  a Bambu P1S. (Choc: 22.5, 9.6 and 7.5 mm.)
- The centre height is set by the touchpad passing over the Feather.
- Top in three pieces, printed key side down: two halves that screw to the lid,
  and a flat centre piece (screen end, ridge and touchpad deck) held by a ledge
  under each half (no screws or glue).
- Azoteq TPS43 touchpad, upright with 43 mm across, flush in the deck.

## Productivity layer (in the firmware, not yet tried)

The two `#` thumb keys only open this layer; they are not sent as steno keys.

- **Hold** either one: the layer is on while it is held. The thumb keys on that
  side are hard to reach then, so hold the other side's `#` to use them.
- **Tap** either one: the layer stays on. Tap again, or press a `*`, to leave.

Open: without a steno number key, Plover's number strokes cannot be typed.
Digits need a place of their own.

| Left | Does | Right | Does |
|---|---|---|---|
| `T` | Alt+Tab | `P` / `R` `B` `G` | Up / Left Down Right |
| `P` | Language (Win+Space) | `L` `T` `D` | Bluetooth device 1, 2, 3 |
| `H` | Print Screen | `S` | Switch USB / Bluetooth |
| `K` `W` `R` | Ctrl+X, Ctrl+C, Ctrl+V | `Z` (hold) | Forget the pairing |
| `A` (hold) | Alt | `E` | Backspace |
| `O` | Enter | `U` | Delete |

## Files

| Folder or file | Contents |
|---|---|
| `scripts/` | All sources: Python and OpenSCAD |
| `steno-keyboard.3mf` | Slicer project, one group of parts per plate |
| `BOM.md` | Parts checklist and bill of materials |
| `firmware/` | [ZMK firmware](firmware/README.md): config, key map, GitHub build |
| `stls/` | Printable parts |
| `wiring/` | [Wiring instructions](wiring/WIRING.md) and pictures |
| `renders/` | Pictures of the keyboard |

| Script | Purpose |
|---|---|
| `switches.py` | The switch type and all that depends on it; writes `switch_data.scad` |
| `layout.py` | Key, board and outline positions (the unfolded plate) |
| `tent.py` | Folds the layout and places screws; writes `tent_data.scad` |
| `tent.scad` | The 3D model: top, lid, socket boards, coupons, fit checks |
| `build.py` | Renders all parts and runs the fit checks in parallel |
| `keycaps.py`, `keycaps.scad` | Flat keycaps with inlaid black legends |
| `wiring.py` | Matrix, controller pins and the wire grooves; checks them |
| `wiring_doc.py`, `wiring_schematic.py` | Write the wiring instructions and pictures |
| `firmware.py` | Writes the ZMK matrix and key map from `wiring.py` |
| `draw_test_board.py`, `draw_matrix_board.py` | Wiring pictures of the two test boards |
| `render_matrix.py` | 3D pictures of the 2 x 2 board: depths in colour, and wired |
| `make_3mf.py` | Packs the parts into the slicer project |
| `paths.py` | Where the folders are |

## Build

Needs Python and OpenSCAD. `build.py` uses the newest development build found in
`%LOCALAPPDATA%\Programs\OpenSCAD\snapshot-*` (tested with 2026.11.29, Manifold
engine), otherwise 2021.01. Set `OPENSCAD` to use another program. Running
`layout.py` and the pictures also needs Pillow.

```powershell
python scripts/tent.py 6
python scripts/keycaps.py
python scripts/build.py
python scripts/wiring_doc.py
```

Run `tent.py` after changing `layout.py` (the argument is the slope in degrees).
`python scripts/build.py coupon`, `parts` or `check` does only that step.

`layout.py` on its own writes `layout.png` and `layout.svg` into `renders/`, a
flat paper-test drawing.

## Printing

`steno-keyboard.3mf` is an OrcaSlicer-ready project with six plates (coupons,
socket boards, lid, top pieces, keycaps, 2 x 2 matrix test). It selects the user printer preset
`Bambu Lab P1S`, the smooth PEI (high temperature) plate, 0.20 mm layers and
Bambu PLA Basic. Supports are on for `top_center` only. Rebuild it after the STL
files change with `python scripts/make_3mf.py`. It keeps the settings you saved in
the slicer; add `--fresh` to reset them.

1. `coupon_plate`, `coupon_board`, `keycaps_fit_test` and `keycaps_pair_test`:
   pick the stem socket (1 to 3 dots, tight to loose: slots 1.25/1.10,
   1.32/1.17, 1.40/1.25 mm; set `mx_slot` in `keycaps.scad`; for Choc the dots
   are prongs, set `prong`), check switch, socket and wire-groove fit, and that
   the tall cap and its stabiliser move without binding.
2. `board_left`, `board_right`: socket pockets up, as exported.
3. `lid` flat.
4. `top_left`, `top_right`, `top_center` key side down, as exported.

Before the socket boards, try wiring several keys on `matrix_plate` and
`matrix_board` (plate 6): see "Test board" in [WIRING.md](wiring/WIRING.md).

Keycaps (plate 5): `keycaps_body` in white and `keycaps_legend` in black, face
down, two filaments. Print the test caps first.

Assembly: wire the socket boards, screw them under the halves, set `top_center`
between the halves with the ledges under them, then screw the halves to the lid.

## Parts

Checklist and bill of materials: [BOM.md](BOM.md).

Check battery polarity against Adafruit's before plugging it in, and check that
the Feather's charge current suits the cell.

## Wiring

Hand wired, one 3 x 5 or 3 x 6 matrix per half (rows of their own) on 17 pins, so
no wire runs from one half to the other; wires and diodes lie in grooves under the
socket boards. See [WIRING.md](wiring/WIRING.md).

![Wiring schematic](wiring/wiring_schematic.png)

## Not yet verified or designed

The fit checks use simplified part models; only the test pieces may have been
printed.

- Socket thickness (1.8 mm assumed) and pocket fit; wire and diode grooves.
- Choc version only: the diode pockets of the thumb keys and the tall keys run
  into their sockets' pockets, so a diode may not fit (`scripts/wiring.py` lists
  them). Fix before printing Choc boards. MX is clear.
- MX switch and stem sizes are typical published values, not measured from yours.
  Keycap height assumes a stem top 10.2 mm above the plate.
- Stabiliser cut-outs, wire notch and height are published or assumed values
  (`STAB` in `switches.py`): try yours in the test plate first.
- Tall caps on two switches (`"pair"`, Choc): a press at one end may bind, and a
  press in the middle takes about twice the force.
- Board screws hold in about 2.5 mm of plastic (1.5 mm with Choc and M2 x 5).
- The thin walls of the screen end, beside the Feather.
- OLED window size and position: measure the module.
- Feather hold-down (foam tape for now) and room for the battery plug.
- Strength of the thin lid pillars; whether six screws keep the long edges closed.
- No power switch opening or reset button access.
- Keycap stem fit and strength; the wall round the cross is under 1 mm.
- The Choc version also keeps its walls round the switch (`skirt_*`).
- Touchpad: set `pad_t` in `tent.scad` to your module (2.3 mylar assumed, glass is
  2.73); pocket fit, parts behind it, cable room and the ZMK driver are untested.
- Firmware: written, not flashed. Screen and touchpad are not in it yet; see
  [firmware/README.md](firmware/README.md).
