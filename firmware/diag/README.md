# Boot diagnostics

Blinky variants built by CI (`blinky-*`), each changing one thing the Feather's uf2 board
definition does before `main()`. Flash one; if the red LED blinks once a second, that change is the fix.

| Variant | Change |
|---|---|
| `blinky` | none (control) |
| `blinky-rc` | `rc.conf`: low-frequency clock from the RC oscillator, not the crystal |
| `blinky-ldo` | `ldo.overlay`: LDO instead of DC/DC |
| `blinky-nonreset` | `nonreset.overlay`: no UICR reset-pin write |
| `blinky-nocdc` | `nocdc.conf`: no USB serial console |
| `blinky-min` | all of the above |
