# Steno keyboard

A wireless, tented ("prism") steno keyboard: 3D-printed case, hand-wired MX
hotswap sockets, ZMK firmware.

![Exploded view](hotswap_preview.png)

## Design

- Layout: `#` bars, one tall `S`, a tall `*` on each half, `A O` / `E U` thumbs.
- 27 MX switches, 7 of them 2u with plate-mount stabilisers.
- Halves angled 25 degrees apart and sloped 6 degrees down from a flat centre ridge.
- Centre stack: Li-Po battery, Adafruit Feather nRF52840 Express, 0.91" SSD1306 OLED.
- Footprint 248.7 x 120.2 mm; about 23.4 mm high at the centre, 10.5 mm at the
  outer edges (top of plate). Prints on a Bambu P1S.

## Files

| File | Purpose |
|---|---|
| `layout.py` | Key, board and outline positions (the unfolded plate) |
| `tent.py` | Folds the layout and places screws; writes `tent_data.scad` |
| `tent.scad` | The 3D model: top, lid, socket boards, coupons, fit checks |
| `build.py` | Renders all parts and runs the fit checks in parallel |
| `stl/` | Current printable parts |

## Build

Needs Python and OpenSCAD. `build.py` uses the newest development build found in
`%LOCALAPPDATA%\Programs\OpenSCAD\snapshot-*` (tested with 2026.11.29, Manifold
engine), otherwise 2021.01. Set `OPENSCAD` to use another program. Running
`layout.py` also needs Pillow.

```powershell
python tent.py 6
python build.py
```

Run `tent.py` after changing `layout.py` (the argument is the slope in degrees).
`python build.py coupon`, `parts` or `check` does only that step.

`layout.py` on its own writes `layout.png` and `layout.svg`, a flat paper-test
drawing. Its battery position is left over from the earlier flat design; the case
puts the battery under the Feather (see `tent.py`).

## Printing

1. `coupon_plate` and `coupon_board`: check switch, stabiliser and socket fit.
2. `board_left`, `board_right`: socket pockets up, as exported.
3. `lid` flat. `top` with supports.

## Parts

| Qty | Part |
|---|---|
| 27 | MX switches |
| 27 | Kailh MX hotswap sockets (CPG151101S11) |
| 27 | Matrix diodes (5 x 6 matrix, 11 pins) |
| 7 | 2u plate-mount stabilisers |
| 10 | M2 x 6 countersunk screws (3 more for the coupon) |
| 1 | Adafruit Feather nRF52840 Express |
| 1 | 0.91" 128x32 I2C OLED, without a soldered header |
| 1 | [Li-Po 902040, 700 mAh](https://arduino.ua/prod7602-akymylyator-li-po-700mach-3-7v-formaty-902040) |
| 1 | [JST PH 2.0 lead](https://arduino.ua/prod3251-konnektor-2-pin-s-razyomami-jst-10-sm) |

Check battery polarity against Adafruit's before plugging it in, and check that
the Feather's charge current suits the cell.

## Not yet verified or designed

Nothing has been test-printed. The fit checks use simplified part models.

- Socket thickness (1.8 mm assumed) and pocket fit.
- Stabiliser clearance above the socket boards; diode grooves.
- OLED window size and position: measure the module.
- Feather hold-down (foam tape for now) and room for the battery plug.
- Strength of the thin lid pillars; whether six screws keep the long edges closed.
- No power switch opening or reset button access.
- ZMK firmware is not started.
