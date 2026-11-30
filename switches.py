"""Everything that depends on the kind of switch, in one place.

Change TYPE, then run the build steps in the README: plate, socket pockets,
heights, wire grooves and keycap stems all follow. Writes switch_data.scad.

All positions are in mm in a switch's own frame, seen from above, y away from
you. Both sets put the hotswap socket in the front half of the switch.
"""
TYPE = "mx"             # "mx" or "choc"

CHOC = dict(
    label="Kailh Choc v1", socket="CPG135001S30", travel=3.0,
    body=15.0,                  # widest part of the switch
    plate=1.2, cut=13.8,        # plate thickness and square cut-out
    seat=2.2,                   # plate top to the top of the socket board
    # hotswap socket: outline and solder contacts, from the KiCad footprint
    # (daprice/keyswitches.pretty)
    socket_body=[(-7, -1.5), (-2.5, -1.5), (-2.5, -2.2), (-2.06, -3.26),
                 (-1, -3.7), (1.5, -3.7), (2, -4.2), (2, -7.7), (1.5, -8.2),
                 (-1.5, -8.2), (-2, -7.7), (-2, -6.7), (-2.15, -6.35),
                 (-2.5, -6.2), (-7, -6.2)],
    socket_tabs=[(-9.6, -5.1, 2.7, 2.7), (1.95, -7.35, 2.7, 2.7)],  # x, y, w, h
    socket_t=1.8,
    # holes through the socket board
    centre_d=3.7, peg_x=5.5, peg_d=2.0, pin_d=3.1,
    pins=[(0, -5.95), (-5, -3.75)],
    extra_holes=[(5.22, 4.2, 1.3)],     # x, y, diameter: some versions' LED pins
    pillar_at=(-1.8, -4.9),     # lid pillar under the socket body
    board_x=-10.7,              # left edge of the board round one switch
    socket_room=((-9.7, 4.75), (-8.4, -1.4)),   # x and y range the socket needs
    stop_centre=-0.25,          # board square round a switch, as tent.py sees it
    below=5.7,                  # plate top to the underside of a socket board
    # the switch itself, for the fit checks: below the plate ...
    post=(3.2, 3.0),            # centre post: diameter, length below the board top
    peg=(1.8, 3.0),
    legs=[(0, -5.9), (-5, -3.8)], leg=(1.1, 2.65),
    # ... and above it: housing, opening round the stem, the stem in pictures
    top=15.0, top_h=2.8, top_open=(10.6, 4.8), stem_show=(10.0, 4.4, 0.5, 5.3),
    # wiring: socket contacts (A to the diode, B to the column) and grooves
    contact_a=(-8.3, -3.75), contact_b=(3.3, -6.05),
    row_at=-10.5, thumb_row_at=-9.0,    # row groove from the switch centre
    key_slant=0.0,              # sideways run of a finger key's diode
    pair_slant=2.0,             # tall keys: inward, as 'S' is near the round edge
    thumb_slant=3.5,            # known fault: see "Not yet verified" in README.md
    jumper_bend=0.0,            # tall keys: the jumper steps this far past a peg
    duct_y=-4.6,                # the shared way to the controller
    thumb_turn={-1: (-23.0, -29.0), 1: (-23.0, -29.0)},  # a column heads for its
                                # thumb key between these y, by half
    riser={-1: -11.4, 1: 7.4},  # where the rows come back to the duct
    corridor={-1: -18.0, 1: 13.5},      # between the two thumb sockets
)

MX = dict(
    label="MX", socket="CPG151101S11", travel=4.0,
    body=15.6,
    plate=1.5, cut=14.0,
    seat=5.0,
    # the KiCad outline turned half round, so that the pins are towards the front
    socket_body=[(6.35, -0.635), (2.46, -0.635), (1.2, -1.0), (0.35, -1.75),
                 (0, -2.54), (-5.08, -2.54), (-5.08, -6.985), (3.81, -6.985),
                 (5.1, -6.65), (6.0, -5.75), (6.35, -4.445)],
    socket_tabs=[(-7.9, -6.55, 2.9, 2.95), (6.25, -4.0, 2.85, 2.95)],
    socket_t=1.8,
    centre_d=4.1, peg_x=5.08, peg_d=1.9, pin_d=3.0,
    pins=[(-2.54, -5.08), (3.81, -2.54)],
    extra_holes=[],
    pillar_at=(0.0, -4.8),
    board_x=-9.5,
    socket_room=((-8.0, 9.2), (-7.1, -0.55)),
    stop_centre=0.25,
    below=8.5,
    post=(3.9, 3.0),
    peg=(1.7, 3.0),
    legs=[(-2.54, -5.08), (3.81, -2.54)], leg=(1.4, 3.3),
    top=15.6, top_h=6.6, top_open=(7.2, 7.2), stem_show=(4.1, 4.1, 6.4, 3.8),
    contact_a=(-6.45, -5.07), contact_b=(7.67, -2.53),
    row_at=-10.8, thumb_row_at=-10.8,
    key_slant=-1.0,             # outwards, clear of the socket's corner
    pair_slant=-0.5,
    thumb_slant=0.8,
    jumper_bend=1.0,
    duct_y=-4.45,
    thumb_turn={-1: (-15.0, -23.0), 1: (-22.5, -30.0)},
    riser={-1: -11.4, 1: 7.4},
    corridor={-1: -18.0, 1: 13.5},
)

S = {"choc": CHOC, "mx": MX}[TYPE]


def write_scad(path="switch_data.scad"):
    def value(v):
        if isinstance(v, str):
            return f'"{v}"'
        if isinstance(v, (list, tuple)):
            return "[" + ", ".join(value(item) for item in v) + "]"
        return f"{v:g}"

    names = {"switch_type": TYPE}
    for name in ("travel", "plate", "seat", "socket_body", "socket_tabs", "socket_t",
                 "centre_d", "peg_x", "peg_d", "pin_d", "pins", "extra_holes",
                 "pillar_at", "board_x", "post", "peg", "legs", "leg", "top_h",
                 "top_open", "stem_show"):
        names[name] = S[name]
    names["switch_travel"] = names.pop("travel")
    names["switch_cut"] = S["cut"]
    names["switch_top"] = S["top"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("// Generated by tent.py and keycaps.py from switches.py.\n")
        for name, v in names.items():
            f.write(f"{name} = {value(v)};\n")
