# Parts checklist and bill of materials

For the current design: MX switches, one switch and a stabiliser under each tall
key, rows of their own on each half, plug-in blocks on the Feather. Choc builds
need different switches, sockets and screws.

Prices and stock are not checked. Links are to arduino.ua.

## Checklist

### Electronics
- [x] 1 x Adafruit Feather nRF52840 Express (not the Sense: it has I2C pull-ups on
      the pins that carry rows R4 and R5)
- [ ] 1 x 0.91" 128x32 I2C OLED (SSD1306), without a soldered header
- [x] 1 x Azoteq TPS43 touchpad
- [ ] 1 x 6-way cable or adapter for the touchpad's connector
- [ ] 1 x [Li-Po 902040, 700 mAh](https://arduino.ua/prod7602-akymylyator-li-po-700mach-3-7v-formaty-902040)
- [ ] 1 x [JST PH 2.0 lead](https://arduino.ua/prod3251-konnektor-2-pin-s-razyomami-jst-10-sm) (only if the cell has no matching plug)
- [ ] 1 x USB data cable that fits your Feather's socket

### Switches and mechanics
- [x] 25 x MX switches, 3-pin or 5-pin (buy 1-2 spares)
- [x] 25 x Kailh MX hotswap sockets, CPG151101S11 (buy spares)
- [ ] 3 x 2u plate-mount stabilisers, Cherry style (PCB-mount ones do not fit)
- [ ] 10 x M2 x 6 countersunk screws: 6 lid to top, 4 socket boards
- [ ] 3 x M2 x 6 countersunk screws for the 2 x 2 test board

### Wiring
- [x] 25 x [1N4148 diodes, DO-35](https://arduino.ua/prod4882-diod-1n4148-do-35-200ma-100v) (buy spares)
- [x] 5 m [30 AWG silicone wire, 0.8 mm outside](https://arduino.ua/prod8095-kabel-30awg-v-silikonovii-izolyacii-50-sm-chornii), several colours
      (the matrix needs about 2.7 m)
- [ ] 2.54 mm male pin header for the Feather, pins up: 1 x 16 and 1 x 12
- [ ] 2.54 mm female headers or Dupont housings for the plug-in blocks: 1 x 5,
      1 x 3, 1 x 9
- [ ] A few Dupont leads or single female contacts for 3V, GND, SCK, MO, A5, D2

### Printed parts (`steno-keyboard.3mf`)
- [ ] Plate 1, test pieces: `coupon_plate`, `coupon_board`, `keycaps_fit_test`,
      `keycaps_pair_test`
- [ ] Plate 2: `board_left`, `board_right`
- [ ] Plate 3: `lid`
- [ ] Plate 4: `top_left`, `top_right`, `top_center` (supports on `top_center` only)
- [ ] Plate 5: `keycaps_body` (white) with `keycaps_legend` (black)
- [ ] Plate 6, wiring test: `matrix_plate`, `matrix_board`

### Consumables and tools
- [ ] PLA or PETG filament; white and black for the keycaps (PETG stands soldering
      heat better on the socket boards)
- [ ] Solder, flux, fine-tip soldering iron
- [ ] Wire stripper, flush cutters, tweezers
- [ ] Multimeter with a diode mode
- [ ] Kapton tape (holds wires while soldering)
- [ ] Foam tape (holds the Feather down)
- [ ] Hot glue or thick CA glue (holds wires in the grooves)
- [ ] Crimping tool, only for crimped Dupont housings

### Optional
- [ ] 2 x 4.7 k resistors, SDA and SCL to 3V, if neither the OLED nor the touchpad
      has pull-ups (the Feather has none)
- [ ] Power switch between EN and GND (the case has no opening for it yet)

## Bill of materials

| # | Part | Qty | Notes |
|---|---|---|---|
| 1 | Adafruit Feather nRF52840 Express | 1 | Controller, Bluetooth, battery charger |
| 2 | OLED 0.91" 128x32, SSD1306, I2C | 1 | Measure it: window size is assumed |
| 3 | Azoteq TPS43 touchpad | 1 | Measure its thickness (`pad_t` in `tent.scad`) |
| 4 | 6-way touchpad cable or adapter | 1 | Match the connector pitch of your module |
| 5 | Li-Po 902040, 700 mAh | 1 | Check polarity and charge current first |
| 6 | JST PH 2.0 lead | 0-1 | |
| 7 | MX switch | 25 | |
| 8 | Kailh MX hotswap socket CPG151101S11 | 25 | |
| 9 | 2u plate-mount stabiliser | 3 | Tall `S` and the two `*` |
| 10 | M2 x 6 countersunk screw | 10 + 3 | 3 are for the test board |
| 11 | 1N4148 diode, DO-35 | 25 | One per key |
| 12 | 30 AWG silicone wire, 0.8 mm | 5 m | |
| 13 | Male pin header 2.54 mm, 1 x 16 and 1 x 12 | 1 each | On the Feather |
| 14 | Female header or Dupont housing, 1 x 5, 1 x 3, 1 x 9 | 1 each | Plug-in blocks |
| 15 | Dupont leads or female contacts | 6 | Screen and touchpad |
| 16 | Resistor 4.7 k | 0-2 | I2C pull-ups |
| 17 | Power switch | 0-1 | |
| 18 | Printed parts | 14 STLs | 8 keyboard files, 6 test files, in `stls/` |

## Shop links

If your viewer does not open links, copy an address from here.

Li-Po 902040, 700 mAh:

```
https://arduino.ua/prod7602-akymylyator-li-po-700mach-3-7v-formaty-902040
```

JST PH 2.0 lead:

```
https://arduino.ua/prod3251-konnektor-2-pin-s-razyomami-jst-10-sm
```

1N4148 diodes, DO-35:

```
https://arduino.ua/prod4882-diod-1n4148-do-35-200ma-100v
```

30 AWG silicone wire:

```
https://arduino.ua/prod8095-kabel-30awg-v-silikonovii-izolyacii-50-sm-chornii
```

## Check before buying

- **OLED, touchpad and stabilisers:** the case was modelled from published or
  assumed sizes. Print the test pieces and compare your parts.
- **Battery:** compare its plug polarity with Adafruit's before plugging it in.
- **Feather's headers:** the plug-in blocks need pins on top, and their height in
  the closed case is not verified.
- **I2C pull-ups:** from Adafruit's guide, the Express has none; the schematic file
  itself was not checked.

Wiring order and pin map: [wiring/WIRING.md](wiring/WIRING.md).
