"""Write the ZMK firmware config that depends on the wiring: the matrix and the keymap.

usage: python scripts/firmware.py

Reads the matrix and the controller pins from wiring.py and writes into firmware/:
    boards/shields/steno_keyboard/steno_keyboard.overlay   pins, matrix, battery
    steno_keyboard.keymap                                  steno layer, productivity layer
The other files in firmware/ are written by hand.

The steno layer uses Plover's default keyboard machine (QWERTY positions), so Plover
needs: Machine = Keyboard, with n-key rollover from the keyboard (ZMK: NKRO on).
"""
import wiring as W
from paths import ROOT

OUT = ROOT / "firmware"
SHIELD = OUT / "boards" / "shields" / "steno_keyboard"

# Physical order of the keys, which is the order of the matrix transform and of the keymap.
# (half, legend key in wiring.py's matrix, label)
LEFT = [("#2", "#"), ("A2", "A"), ("O2", "O"),
        ("S0", "S"), ("K1", "K"), ("W1", "W"), ("R1", "R"), ("*0", "*"),
        ("T0", "T"), ("P0", "P"), ("H0", "H")]
RIGHT = [("E2", "E"), ("U2", "U"), ("#2", "#"),
         ("*0", "*"), ("R1", "R"), ("B1", "B"), ("G1", "G"), ("S1", "S"), ("Z1", "Z"),
         ("F0", "F"), ("P0", "P"), ("L0", "L"), ("T0", "T"), ("D0", "D")]
# line breaks in the keymap: keys per row of each half
LEFT_ROWS, RIGHT_ROWS = [3, 5, 3], [3, 6, 5]

# Steno layer: Plover's default keyboard machine. The tall S is S1 and S2 together.
STENO = {
    "L": {"S": "&steno_s", "T": "&kp W", "K": "&kp S", "P": "&kp E", "W": "&kp D",
          "H": "&kp R", "R": "&kp F", "A": "&kp C", "O": "&kp V", "*": "&kp T",
          "#": "&lt_tog 1 1"},
    "R": {"E": "&kp N", "U": "&kp M", "F": "&kp U", "R": "&kp J", "P": "&kp I",
          "B": "&kp K", "L": "&kp O", "G": "&kp L", "T": "&kp P", "S": "&kp SEMI",
          "D": "&kp LBKT", "Z": "&kp SQT", "*": "&kp Y", "#": "&lt_tog 1 1"},
}
# Productivity layer (README): the # keys open it, a * leaves it.
EXTRA = {
    "L": {"S": "&none", "T": "&kp LA(TAB)", "K": "&kp LC(X)", "P": "&kp LG(SPACE)",
          "W": "&kp LC(C)", "H": "&kp PSCRN", "R": "&kp LC(V)", "A": "&kp LALT",
          "O": "&kp RET", "*": "&to 0", "#": "&tog 1"},
    "R": {"E": "&kp BSPC", "U": "&kp DEL", "F": "&none", "R": "&kp LEFT", "P": "&kp UP",
          "B": "&kp DOWN", "L": "&bt BT_SEL 0", "G": "&kp RIGHT", "T": "&bt BT_SEL 1",
          "S": "&out OUT_TOG", "D": "&bt BT_SEL 2", "Z": "&z_hold_clr 0 0",
          "*": "&to 0", "#": "&tog 1"},
}


def keys():
    """(half, label, row, column, net names) in keymap order; columns and rows as the controller sees them."""
    out = []
    for half, order, matrix, col0, row0 in (("L", LEFT, W.LEFT_MATRIX, 0, 0),
                                            ("R", RIGHT, W.RIGHT_MATRIX, 5, 3)):
        for key, label in order:
            row, col = matrix[key]
            out.append((half, label, row + row0, col + col0))
    return out


def gpio(net):
    _, port, pin = W.PINS[net]
    return f"&gpio{port} {pin}"


def overlay():
    cols = [f"C{i}" for i in range(11)]
    rows = [f"R{i}" for i in range(6)]
    k = keys()
    assert len(k) == 25 and len({(r, c) for _, _, r, c in k}) == 25
    lines = [f"        , <{gpio(n)} GPIO_ACTIVE_HIGH>   // {n} {W.PINS[n][0]}" for n in cols]
    lines[0] = "        = " + lines[0][10:]
    col_gpios = "\n".join(lines)
    lines = [f"        , <{gpio(n)} (GPIO_ACTIVE_HIGH | GPIO_PULL_DOWN)>   // {n} {W.PINS[n][0]}"
             for n in rows]
    lines[0] = "        = " + lines[0][10:]
    row_gpios = "\n".join(lines)
    entries, i = [], 0
    for rows_of, half in ((LEFT_ROWS, "L"), (RIGHT_ROWS, "R")):
        for n in rows_of:
            chunk = k[i:i + n]
            i += n
            entries.append("            " + " ".join(f"RC({r},{c})" for _, _, r, c in chunk)
                           + "   // " + " ".join(label for _, label, _, _ in chunk))
    transform = "\n".join(entries)
    return f"""/*
 * Steno keyboard: Adafruit Feather nRF52840 Express, one 6 x 11 matrix (rows R0-R2 are the
 * left half, R3-R5 the right half). Written by scripts/firmware.py from scripts/wiring.py:
 * change the wiring there, not here.
 */

#include <dt-bindings/zmk/matrix_transform.h>

/ {{
    chosen {{
        zmk,kscan = &kscan0;
        zmk,physical-layout = &physical_layout0;
        zmk,battery = &zmk_vbatt;
    }};

    kscan0: kscan0 {{
        compatible = "zmk,kscan-gpio-matrix";
        diode-direction = "col2row";
        wakeup-source;

        col-gpios
{col_gpios}
        ;

        row-gpios
{row_gpios}
        ;
    }};

    default_transform: keymap_transform0 {{
        compatible = "zmk,matrix-transform";
        columns = <11>;
        rows = <6>;
        map = <
{transform}
        >;
    }};

    physical_layout0: physical_layout_0 {{
        compatible = "zmk,physical-layout";
        display-name = "Steno";
        kscan = <&kscan0>;
        transform = <&default_transform>;
    }};
}};

/* The Feather's battery divider (P0.29, 2 x 100 k), read by ZMK. The board's own vbatt node
   has no label, so this is a second node on the same ADC channel. */
/ {{
    zmk_vbatt: zmk_vbatt {{
        compatible = "zmk,battery-voltage-divider";
        io-channels = <&adc 5>;
        output-ohms = <100000>;
        full-ohms = <(100000 + 100000)>;
    }};
}};

/* The board turns on peripherals whose pins are now rows: UART (RX, TX), I2C (SDA, SCL),
   SPI (MI). The external flash is not used. */
&uart0 {{ status = "disabled"; }};
&i2c0 {{ status = "disabled"; }};
&spi1 {{ status = "disabled"; }};
&qspi {{ status = "disabled"; }};
"""


def layer(table, name, comment):
    rows_text = []
    k = keys()
    i = 0
    for rows_of in (LEFT_ROWS, RIGHT_ROWS):
        for n in rows_of:
            chunk = k[i:i + n]
            i += n
            rows_text.append(chunk)
    out = [f"        {name} {{  // {comment}", "            bindings = <"]
    for chunk in rows_text:
        half = chunk[0][0]
        cells = [table[half][label] for _, label, _, _ in chunk]
        labels = " ".join(label for _, label, _, _ in chunk)
        out.append("                " + "  ".join(f"{c:<13}" for c in cells).rstrip()
                   + f"   // {'left' if half == 'L' else 'right'}: {labels}")
    out += ["            >;", "        };"]
    return "\n".join(out)


def keymap():
    return f"""/*
 * Steno keyboard. Written by scripts/firmware.py: edit STENO and EXTRA there.
 *
 * Layer 0 types Plover's default QWERTY steno positions, so set Plover's machine to
 * "Keyboard". Layer 1 is the productivity layer from the README: hold or tap a # key.
 */

#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
#include <dt-bindings/zmk/bt.h>
#include <dt-bindings/zmk/outputs.h>

/ {{
    behaviors {{
        /* hold: layer while held; tap: layer stays on (tap # or a * to leave) */
        lt_tog: layer_hold_toggle {{
            compatible = "zmk,behavior-hold-tap";
            #binding-cells = <2>;
            flavor = "hold-preferred";
            tapping-term-ms = <200>;
            bindings = <&mo>, <&tog>;
        }};

        /* hold Z for 1.5 s to forget the pairing of the current Bluetooth device; a tap does nothing.
           tap-preferred: other keys pressed meanwhile do not trigger it. */
        z_hold_clr: bt_clear_on_hold {{
            compatible = "zmk,behavior-hold-tap";
            #binding-cells = <2>;
            flavor = "tap-preferred";
            tapping-term-ms = <1500>;
            bindings = <&bt_clear>, <&none>;
        }};
    }};

    macros {{
        /* the tall S key is S1 and S2 together (Plover: Q and A) */
        steno_s: steno_s {{
            compatible = "zmk,behavior-macro";
            #binding-cells = <0>;
            wait-ms = <1>;
            tap-ms = <1>;
            bindings = <&macro_press &kp Q &kp A>
                     , <&macro_pause_for_release>
                     , <&macro_release &kp Q &kp A>;
        }};

        bt_clear: bt_clear {{
            compatible = "zmk,behavior-macro";
            #binding-cells = <0>;
            bindings = <&macro_tap &bt BT_CLR 0>;
        }};
    }};

    keymap {{
        compatible = "zmk,keymap";

{layer(STENO, "steno", "layer 0: steno keys, Plover keyboard machine")}

{layer(EXTRA, "extra", "layer 1: productivity")}
    }};
}};
"""


def main():
    SHIELD.mkdir(parents=True, exist_ok=True)
    (SHIELD / "steno_keyboard.overlay").write_text(overlay(), encoding="utf-8", newline="\n")
    (OUT / "steno_keyboard.keymap").write_text(keymap(), encoding="utf-8", newline="\n")
    print("wrote", SHIELD / "steno_keyboard.overlay")
    print("wrote", OUT / "steno_keyboard.keymap")


if __name__ == "__main__":
    main()
