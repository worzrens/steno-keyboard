// Tented "prism" case: flat centre ridge (OLED over Feather over battery) and
// two sloped key plates with hotswap sockets. Units: mm. Data from tent.py; all
// that depends on the switch (MX or Choc) comes from switches.py.
//
// The top is printed as three pieces, each with its key side flat on the bed:
// two halves and the flat centre piece (screen end, ridge and touchpad deck). The
// halves screw to the lid; the centre stands on the lid and has a ledge under
// each half, so it needs no screws or glue.
//
// Under each half a "socket board" holds the Kailh sockets, its top face where
// the circuit board would be. It screws to standoffs under the plate, and a pillar on the lid sits
// under every socket so that pushing a switch in cannot push the socket out.
include <tent_data.scad>
include <switch_data.scad>
include <keycaps_data.scad>
include <wiring_data.scad>   // wire grooves, from wiring.py
use <keycaps.scad>

part = "assembly"; // top_left | top_right | top_center | lid | board_left |
                   // board_right | coupon_plate | coupon_board | matrix_plate |
                   // matrix_board | assembly | exploded | render | check_parts
pair = 1;          // check_parts only: which pair, 1-21

/* [Case] */
lid = 1.6;
wall = 1.6;

/* [Top pieces] */
seam = 0.1;                         // gap between the ridge and each half
ledge_lap = 2.5;                    // how far the ledge reaches under a half
ledge_t = 1.2;
ledge_gap = 0.12;                   // between the ledge and the plate above it

/* [Touchpad: measure your module] */
pad_t = 2.3;                        // overlay + circuit board (glass one: 2.73)
pad_fit = 0.35;                     // clearance around the module
pad_seat = 1.5;                     // how far the 45 degree seat narrows
pad_parts = 1.2;                    // components behind the circuit board

/* [Centre stack] */
cell_h = 9.0;                       // battery thickness
board_z = lid + cell_h + 1.0;       // underside of the Feather
feather_h = 7.2;
oled_pcb = 1.2;
window = [11.8, 30.5];              // OLED glass opening: measure your module
usb_opening = [12.5, 7.0];
usb_height = 3.0;

/* [Hotswap: measure your sockets and print the coupon] */
pocket_depth = socket_t + 0.05;
board_t = 1.6 + pocket_depth;
socket_fit = 0.1;                   // clearance around the socket pocket
coupon_screws = [[-8, -10], [8, -10], [47, 0]];
board_inner = 14.5;                 // keeps the boards off the centre stack
standoff_d = 4.6;
pillar_d = 3.8;
wire_gap = 1.2;                     // lid to board at the outer edge

/* [Row wires crossing: a channel in the lid] */
channel_x = 16.5;                   // half length, across the case
channel_y = -23.9;                  // first wall, beyond the Feather's end wall
channel_lane = 1.1;                 // room for one wire
channel_wall = 0.8;
channel_h = 2.4;                    // above the lid floor
channel_on = false;                 // on only if the right half's rows cross to the left

/* [Fit] */
boss_d = 5.0;
pilot_d = 1.7;
pilot_depth = 6.0;
clear_d = 2.3;
sink_d = 4.2;

$fn = 40;
// ridge height: tall enough for the stack, and for the outermost switch pins
stack_top = board_z + feather_h + 0.5 + oled_pcb + plate;
pins_top = lid + wire_gap + (seat + board_t) * cos(tilt) + (reach + 9 - ridge) * sin(tilt);
// the touchpad and its parts pass over the front of the Feather
touch_top = board_z + feather_h + pad_t + pad_parts + 0.2;
peak = max(stack_top, pins_top, touch_top);
side = max([for (p = outline) abs(p[0])]) + 1;

// the outline seen from above, without the touchpad deck
module footprint(inset = 0) offset(delta = -inset) polygon(outline);

// Everything below the folded top surface, lowered by `slope` on the halves
// and by `flat` on the ridge.
module under_surface(slope = 0, flat = 0) {
    edge_z = peak - (side - ridge) * tan(tilt) - slope;
    join = tilt == 0 ? ridge : ridge - (slope - flat) / tan(tilt);
    rotate([90, 0, 0]) linear_extrude(400, center = true)
        polygon([[-side, -1], [side, -1], [side, edge_z], [join, peak - flat],
                 [-join, peak - flat], [-side, edge_z]]);
}

module cavity(extra = 0) intersection() {
    linear_extrude(80) footprint(wall - extra);
    under_surface(plate / cos(tilt) - extra, plate - extra);
}

// Place children given in unfolded plate coordinates (z = 0 on the plate top).
module on_plate(k) {
    s = k[0] > 0 ? 1 : -1;
    translate([s * ridge, 0, peak]) rotate([0, s * tilt, 0])
        translate([k[0] - s * ridge, k[1], 0]) rotate(k[2]) children();
}

module standoffs() {      // hang from the plate, the socket boards screw to them
    for (s = board_stops) on_plate([s[0], s[1], 0])
        translate([0, 0, -seat]) cylinder(d = standoff_d, h = seat - plate + 0.05);
}

module top_shell() {
    difference() {
        union() {
            standoffs();
            difference() {
                intersection() {
                    translate([0, 0, lid]) linear_extrude(80) footprint();
                    under_surface();
                }
                cavity();
            }
            intersection() {   // screw bosses, trimmed to the slope
                for (s = screws) translate([s[0], s[1], lid]) cylinder(d = boss_d, h = 60);
                cavity(0.01);
            }
        }
        for (k = keys) on_plate(k)
            translate([0, 0, -plate - 1]) linear_extrude(plate + 2)
                square(switch_cut, center = true);
        for (k = stabs) on_plate(k)
            translate([0, 0, -plate - 1]) linear_extrude(plate + 2)
                stabiliser_2d(k[3]);
        for (s = board_screws) on_plate([s[0], s[1], 0])
            translate([0, 0, -seat - 0.01]) cylinder(d = pilot_d, h = seat - 0.6);
        for (s = screws) translate([s[0], s[1], lid - 0.01])
            cylinder(d = pilot_d, h = pilot_depth);
        centre_openings();
    }
}

// Plate cut-outs of a stabiliser beside a tall key's switch; the key's long side
// runs along y, `wire` is the side (x) its wire is on.
module stabiliser_2d(wire, grow = 0) for (s = [-1, 1]) offset(delta = grow) {
    translate([wire * stab_shift, s * stab_spacing])
        square([stab_cut[1], stab_cut[0]], center = true);
    translate([wire * stab_shift - 2, min(s * stab_spacing, s * stab_reach)])
        square([4, stab_reach - stab_spacing]);
}

// the screen window and the hole for the USB plug
module centre_openings() {
    translate([0, oled_y, peak - plate - 1])
        linear_extrude(plate + 2) square(window, center = true);
    translate([0, board_top, board_z + usb_height])
        rotate([-90, 0, 0]) translate([0, 0, -2])
            linear_extrude(8) offset(r = 1.5)
                square([usb_opening[0] - 3, usb_opening[1] - 3], center = true);
}

// ---- screen end ------------------------------------------------------------
// Behind the screen the centre piece is wider than the ridge and flat, standing
// out between two notches, as the touchpad deck does in front.
module tab_2d(grow = 0) translate([-tab_half - grow, tab_low - grow])
    square([2 * (tab_half + grow), 100]);

module tab_prism(grow = 0) translate([0, 0, -1]) linear_extrude(60) tab_2d(grow);

module screen_end() difference() {
    union() {
        translate([0, 0, peak - plate]) linear_extrude(plate)
            intersection() { footprint(); tab_2d(); }
        translate([0, 0, lid]) linear_extrude(peak - plate - lid + 0.01)
            intersection() {                    // its outer wall
                difference() { footprint(); footprint(wall); }
                tab_2d();
            }
    }
    centre_openings();
}

// Two posts carry the Feather above the battery.
module centre_mount() {
    w = board_size[0]; l = board_size[1]; bottom = board_top - l;
    post = (l - battery_size[1]) / 2 - 0.9;
    for (y = [bottom, board_top - post])
        translate([-7, y, lid]) cube([14, post, board_z - lid]);
    translate([-7, bottom - 1.3, lid]) cube([14, 1.0, board_z - lid + 2.4]);
    for (s = [-1, 1], y = [bottom, board_top - post])
        translate([s * (w / 2 + 0.8) - 0.5, y, lid]) cube([1, post, board_z - lid + 1.6]);
    // bridges from the posts out to the side guides
    for (y = [bottom, board_top - post])
        translate([-w / 2 - 1.3, y, lid]) cube([w + 2.6, post, board_z - lid]);
    // low walls beside the cell
    for (s = [-1, 1])
        translate([s * (battery_size[0] / 2 + 0.65) - 0.4,
                   battery_y - battery_size[1] / 2 + 8, lid])
            cube([0.8, battery_size[1] - 16, 3]);
}

// One half of the top; s = -1 left, +1 right.
module top_side(s) difference() {
    intersection() {
        top_shell();
        translate([s > 0 ? ridge : -ridge - 300, -200, -1]) cube([300, 400, 100]);
    }
    deck_prism(seam);
    tab_prism(seam);
}

// ---- touchpad deck ---------------------------------------------------------
module touchpad_2d(grow = 0) translate([0, touchpad_y])
    offset(r = 4 + grow) square(touchpad_size - [8, 8], center = true);

module deck_2d(grow = 0) touchpad_2d(deck_rim + grow);

module deck_prism(grow = 0) translate([0, 0, -1]) linear_extrude(60) deck_2d(grow);

// the whole case seen from above, deck included
module case_2d(inset = 0) offset(delta = -inset) union() { footprint(); deck_2d(); }

deck_t = pad_t - pad_fit + pad_seat;

module deck() difference() {
    union() {
        translate([0, 0, peak - deck_t]) linear_extrude(deck_t) deck_2d();
        translate([0, 0, lid]) linear_extrude(peak - deck_t - lid + 0.01)
            intersection() {                    // outer wall in front
                difference() { case_2d(); case_2d(wall); }
                deck_2d();
            }
    }
    // pocket, then a seat that the edge of the circuit board rests on
    translate([0, 0, peak - pad_t + pad_fit]) linear_extrude(pad_t)
        touchpad_2d(pad_fit);
    hull() {
        translate([0, 0, peak - pad_t + pad_fit]) linear_extrude(0.01)
            touchpad_2d(pad_fit);
        translate([0, 0, peak - deck_t - 0.02]) linear_extrude(0.01)
            touchpad_2d(pad_fit - pad_seat - 0.02);
    }
}

// Cross-section of the ledge on the right of the ridge, as [x, z].
module ledge_profile() {
    under = peak - plate;                                      // ridge underside
    function below(x) = peak - (x - ridge) * tan(tilt) - plate / cos(tilt) - ledge_gap;
    polygon([[ridge - 2, under + 0.01], [ridge - seam, under + 0.01],
             [ridge, below(ridge)], [ridge + ledge_lap, below(ridge + ledge_lap)],
             [ridge + ledge_lap, below(ridge + ledge_lap) - ledge_t],
             [ridge - 2, under - 0.15 - ledge_t]]);
}

module ledges() difference() {
    intersection() {
        union() for (s = [0, 1]) mirror([s, 0, 0])
            rotate([90, 0, 0]) linear_extrude(400, center = true) ledge_profile();
        linear_extrude(60) footprint(wall + 0.2);
    }
    for (c = screws) translate([c[0], c[1], 0]) cylinder(d = boss_d + 0.6, h = 60);
}

module top_center() {
    difference() {
        union() {
            intersection() {
                top_shell();
                translate([-ridge + seam, -200, -1])
                    cube([2 * (ridge - seam), 400, 100]);
            }
            ledges();
        }
        deck_prism();
        tab_prism();
    }
    deck();
    screen_end();
}

module top_assembly() { top_side(-1); top_side(1); top_center(); }

// The pieces turned key side down, flat on the print bed.
module side_flat(s) rotate([180, 0, 0])
    translate([s * ridge, 0, 0]) rotate([0, -s * tilt, 0])
        translate([-s * ridge, 0, -peak]) top_side(s);

module center_flat() rotate([180, 0, 0]) translate([0, 0, -peak]) top_center();

// The socket's outline with its contacts, seen from above.
module socket_2d(grow = 0) offset(delta = grow) union() {
    polygon(socket_body);
    for (t = socket_tabs) translate([t[0], t[1]]) square([t[2], t[3]]);
}

module socket_holes() {   // switch legs, through the board
    circle(d = centre_d);
    for (x = [-peg_x, peg_x]) translate([x, 0]) circle(d = peg_d);
    for (q = pins) translate(q) circle(d = pin_d);
    for (h = extra_holes) translate([h[0], h[1]]) circle(d = h[2]);
}

// Grooves and diode pockets in the underside of one board, before folding.
module groove_lines_2d(width, points) for (i = [0 : len(points) - 2])
    hull() for (p = [points[i], points[i + 1]]) translate(p) circle(d = width, $fn = 16);
module grooves_2d(s) for (g = grooves) if (g[0] == s) groove_lines_2d(g[1], g[2]);
module diodes_2d(s) for (d = diodes) if (d[0] == s)
    translate([d[1], d[2]]) rotate(d[3]) square([d[4], diode_pocket[0]], center = true);

// Where a column groove goes deeper under a row; z = 0 on the board's underside.
module dip(d) translate([d[1], d[2], 0]) rotate(d[3]) rotate([90, 0, 0])
    linear_extrude(1.2, center = true) intersection() {
        f = d[4];
        polygon([[-f - dip_ramp, -0.1], [f + dip_ramp, -0.1],
                 [f + dip_ramp, groove_depth], [f, dip_depth], [-f, dip_depth],
                 [-f - dip_ramp, groove_depth]]);
        translate([-d[5], -0.2]) square([d[5] + d[6], dip_depth + 0.4]);
    }

// Takes the wall between two side-by-side lanes down to a low ridge on their
// shared floor; z = 0 on the board's underside.
module between_lanes(r) translate([r[1], r[2], 0]) rotate(r[3])
    rotate([90, 0, 90]) linear_extrude(r[4]) {
        a = r[5] / 2;
        h = ridge_size[0]; base = ridge_size[1] / 2; top = ridge_size[2] / 2;
        polygon([[-a, -0.1], [a, -0.1], [a, groove_depth], [base, groove_depth],
                 [top, groove_depth - h], [-top, groove_depth - h],
                 [-base, groove_depth], [-a, groove_depth]]);
    }

// The room inside the walls for a board of one half. A board deeper than the
// Choc one lies further towards the ridge under the slope, so the edges that
// face the ridge are held back by that much.
board_shift = max(0, (seat + board_t - 4.0) * sin(tilt));
module inside(inset, s) intersection() {
    offset(delta = -inset) polygon(plate_outline);
    translate([s * board_shift, 0]) offset(delta = -inset) polygon(plate_outline);
}

// Outline of one board before folding; s = -1 left, +1 right.
module board_2d(s) intersection() {
    fill() union() {     // fill: no gaps left between the pieces
        intersection() {
            inside(wall + 0.8, s);
            hull() {
                for (k = keys) if (k[0] * s > 0)
                    translate([k[0], k[1]]) rotate(k[2])
                        translate([board_x, -9.2]) square([20.2, 18.4]);
            }
        }
        // room for the wires wherever they leave that outline
        intersection() {
            inside(wall + 0.2, s);
            offset(r = 0.9) union() { grooves_2d(s); diodes_2d(s); }
        }
        // ears that carry a socket where the edge rounds in close to it
        intersection() {
            inside(wall + 0.2, s);
            for (k = keys) if (k[0] * s > 0)
                translate([k[0], k[1]]) rotate(k[2]) socket_2d(0.8);
        }
    }
    translate([s > 0 ? board_inner : -board_inner - 200, -100]) square([200, 200]);
}

module socket_board(s) {
    difference() {
        on_plate([s * ridge, 0, 0])
            translate([-s * ridge, 0, -seat - board_t]) linear_extrude(board_t) board_2d(s);
        for (k = keys) if (k[0] * s > 0) on_plate(k) {
            translate([0, 0, -seat - board_t - 1])
                linear_extrude(board_t + 2) socket_holes();
            translate([0, 0, -seat - board_t - 0.01])
                linear_extrude(pocket_depth) socket_2d(socket_fit);
        }
        on_plate([s * ridge, 0, 0]) translate([-s * ridge, 0, -seat - board_t - 0.01]) {
            linear_extrude(groove_depth) grooves_2d(s);
            linear_extrude(diode_pocket[1]) diodes_2d(s);
            for (d = dips) if (d[0] == s) dip(d);
            for (r = ridges) if (r[0] == s) between_lanes(r);
        }
        // the thin top of the board would reach into the touchpad deck
        translate([0, 0, peak - deck_t - 0.3]) linear_extrude(20) deck_2d(0.3);
        for (p = board_screws) if (p[0] * s > 0) on_plate([p[0], p[1], 0])
            translate([0, 0, -seat - board_t - 0.01]) {
                cylinder(d = clear_d, h = board_t + 1);
                cylinder(d1 = sink_d, d2 = clear_d, h = (sink_d - clear_d) / 2);
            }
        // the case screw bosses pass through
        for (c = screws) translate([c[0], c[1], 0]) cylinder(d = boss_d + 0.8, h = 60);
    }
}

// A board laid flat for printing, socket pockets facing up.
module board_flat(s) translate([0, 0, -seat]) rotate([180, 0, 0])
    translate([s * ridge, 0, 0]) rotate([0, -s * tilt, 0])
        translate([-s * ridge, 0, -peak]) socket_board(s);

// One lid pillar under a point given in the frame of a switch `k`.
module pillar(k, at) {
    s = k[0] > 0 ? 1 : -1;
    // the point in plate coordinates, then seen from above
    u = k[0] + at[0] * cos(k[2]) - at[1] * sin(k[2]);
    v = k[1] + at[0] * sin(k[2]) + at[1] * cos(k[2]);
    x = s * ridge + (u - s * ridge) * cos(tilt) - s * (seat + board_t) * sin(tilt);
    translate([x, v, lid - 0.01]) cylinder(d = pillar_d, h = 60);
}

module socket_pillars() intersection() {
    union() for (k = keys) pillar(k, pillar_at);
    // lower the ridge by the same amount, or the profile folds over itself
    under_surface((seat + board_t + 0.1) / cos(tilt),
                  (seat + board_t + 0.1) / cos(tilt));
}

// Three lanes on the lid floor beyond the Feather's end: the right board's row wires
// cross here to the left half, one lane each.
module lid_channel() if (channel_on) intersection() {
    for (i = [0 : 3])
        translate([-channel_x, channel_y - i * (channel_lane + channel_wall) - channel_wall / 2,
                   lid - 0.01]) cube([2 * channel_x, channel_wall, channel_h + 0.01]);
    linear_extrude(60) case_2d(wall + 0.4);
}

module bottom_lid() {
    difference() {
        union() {
            socket_pillars();
            lid_channel();
            linear_extrude(lid) case_2d();
            intersection() {
                centre_mount();
                linear_extrude(80) footprint(wall + 0.15);
            }
        }
        for (s = screws) translate([s[0], s[1], -0.01]) {
            cylinder(d = clear_d, h = lid + 1);
            cylinder(d1 = sink_d, d2 = clear_d, h = (sink_d - clear_d) / 2);
        }
    }
}

// A switch: its body down to the board, then the centre post, two pegs and two
// metal pins
module switches_keepout(e = 0.05) {
    for (k = keys) on_plate(k) {
        translate([0, 0, -seat + e]) linear_extrude(seat - plate - 2 * e)
            square(switch_cut - 2 * e, center = true);
        translate([0, 0, -seat - post[1]]) cylinder(d = post[0], h = post[1] - e);
        for (x = [-peg_x, peg_x])
            translate([x, 0, -seat - peg[1]]) cylinder(d = peg[0], h = peg[1] - e);
        for (q = legs)
            translate([q[0], q[1], -seat - leg[1]]) cylinder(d = leg[0], h = leg[1] - e);
    }
}

// the stabiliser housings, from the plate down towards the socket board
module stabilisers_keepout(e = 0.05) {
    for (k = stabs) on_plate(k)
        translate([0, 0, -seat + e]) linear_extrude(seat - 2 * e)
            stabiliser_2d(k[3], -e);
}

module sockets_keepout() {
    for (k = keys) on_plate(k) difference() {
        translate([0, 0, -seat - board_t + 0.02])
            linear_extrude(socket_t - 0.02) socket_2d(0);
        translate([0, 0, -seat - board_t - 1]) linear_extrude(8) socket_holes();
    }
}

module feather_keepout(e = 0.05) {
    translate([-board_size[0] / 2 + e, board_top - board_size[1] + e, board_z + e])
        cube([board_size[0] - 2 * e, board_size[1] - 2 * e, feather_h - e]);
}

module oled_keepout(e = 0.05) {
    translate([-oled_size[0] / 2, oled_y - oled_size[1] / 2, peak - plate - oled_pcb])
        cube([oled_size[0], oled_size[1], oled_pcb - e]);
}

module battery_keepout(e = 0.05) {
    translate([-battery_size[0] / 2, battery_y - battery_size[1] / 2, lid + e])
        cube([battery_size[0], battery_size[1], cell_h - e]);
}

module pairwise() {
    intersection() { children(0); children(1); }
}

echo(peak = peak, stack_top = stack_top, pins_top = pins_top,
     edge = peak - (side - 1 - ridge) * tan(tilt),
     asm = [peak, ridge, tilt, board_z, board_top, -seat - board_t + 0.5]);

// ---- test coupons: one tall key --------------------------------------------
// Printed key side down, so seen from underneath: front and back swap, as they
// do for the top halves.
// its switches: [y from the key's centre, how far the switch is turned]
coupon_switches = tall == "stab" ? [[0, 180]] : [[-pair_half, 0], [pair_half, 0]];

module coupon_plate() mirror([0, 1, 0]) difference() {
    union() {
        translate([-13, -24, 0]) cube([66, 42, plate]);
        for (p = coupon_screws) translate([p[0], p[1], plate - 0.05])
            cylinder(d = standoff_d, h = seat - plate + 0.05);
    }
    for (w = coupon_switches) translate([30, w[0], -1])
        linear_extrude(plate + 2) square(switch_cut, center = true);
    if (tall == "stab") translate([30, 0, -1])
        linear_extrude(plate + 2) stabiliser_2d(1);
    for (p = coupon_screws) translate([p[0], p[1], 0.6]) cylinder(d = pilot_d, h = seat);
}

module coupon_board() difference() {      // pockets face up
    translate([-13, -18, 0]) cube([66, 42, board_t]);
    // one tall key wired as on the keyboard (mirrored, as the sockets are)
    translate([0, 0, board_t - groove_depth]) linear_extrude(groove_depth + 0.1)
        mirror([0, 1]) for (g = coupon_grooves) groove_lines_2d(1.2, g);
    translate([0, 0, board_t - diode_pocket[1]]) linear_extrude(diode_pocket[1] + 0.1)
        mirror([0, 1]) for (d = coupon_diodes)
            translate([d[0], d[1]]) rotate(d[2])
                square([d[3], diode_pocket[0]], center = true);
    for (w = coupon_switches) translate([30, -w[0], 0]) mirror([0, 1, 0])
        rotate(w[1]) {
            translate([0, 0, -1]) linear_extrude(board_t + 2) socket_holes();
            translate([0, 0, board_t - pocket_depth])
                linear_extrude(pocket_depth + 0.1) socket_2d(socket_fit);
        }
    for (p = coupon_screws) translate([p[0], -p[1], -0.01]) {
        cylinder(d = clear_d, h = board_t + 1);
        translate([0, 0, board_t - (sink_d - clear_d) / 2 + 0.02])
            cylinder(d1 = clear_d, d2 = sink_d, h = (sink_d - clear_d) / 2);
    }
}

// What goes into the coupons, in the frame they are printed in: the plate key
// side down, the board on its standoffs, pockets up. Switch pins and screws are
// where the board's own holes are.
module coupon_hardware(e = 0.05) {
    for (p = coupon_screws) translate([p[0], -p[1], 0.7]) cylinder(d = 1.2, h = seat);
    for (w = coupon_switches) translate([30, w[0], 0]) {
        translate([0, 0, e]) linear_extrude(seat - 2 * e)
            square(switch_cut - 2 * e, center = true);
        mirror([0, 1, 0]) rotate(w[1]) for (q = legs)
            translate([q[0], q[1], seat - e]) cylinder(d = leg[0], h = leg[1]);
    }
    if (tall == "stab") translate([30, 0, e]) linear_extrude(seat - 2 * e)
        stabiliser_2d(1, -e);
}

// ---- test pieces: a 2 x 2 piece of the right half ---------------------------
// Four keys with their real grooves, so that wires cross and share the duct.
// Same sockets, spacing and heights as the keyboard, but flat.
module matrix_slab(h) translate([matrix_box[0], matrix_box[1], 0])
    cube([matrix_box[2] - matrix_box[0], matrix_box[3] - matrix_box[1], h]);

module matrix_plate() mirror([0, 1, 0]) difference() {
    union() {
        matrix_slab(plate);
        for (p = matrix_screws) translate([p[0], p[1], plate - 0.05])
            cylinder(d = standoff_d, h = seat - plate + 0.05);
    }
    for (k = matrix_keys) translate([k[0], k[1], -1])
        linear_extrude(plate + 2) square(switch_cut, center = true);
    for (p = matrix_screws) translate([p[0], p[1], 0.6])
        cylinder(d = pilot_d, h = seat);
}

module matrix_grooves_2d() for (g = matrix_grooves) groove_lines_2d(g[0], g[1]);
module matrix_diodes_2d() for (d = matrix_diodes)
    translate([d[0], d[1]]) rotate(d[2])
        square([d[3], diode_pocket[0]], center = true);

module matrix_board() mirror([0, 1, 0]) difference() {      // pockets face up
    matrix_slab(board_t);
    translate([0, 0, board_t - groove_depth])
        linear_extrude(groove_depth + 0.1) matrix_grooves_2d();
    translate([0, 0, board_t - diode_pocket[1]])
        linear_extrude(diode_pocket[1] + 0.1) matrix_diodes_2d();
    translate([0, 0, board_t]) mirror([0, 0, 1]) {
        for (d = matrix_dips) dip(d);
        for (r = matrix_ridges) between_lanes(r);
    }
    for (k = matrix_keys) translate(k) {
        translate([0, 0, -1]) linear_extrude(board_t + 2) socket_holes();
        translate([0, 0, board_t - pocket_depth])
            linear_extrude(pocket_depth + 0.1) socket_2d(socket_fit);
    }
    for (p = matrix_screws) translate([p[0], p[1], -0.01]) {
        cylinder(d = clear_d, h = board_t + 1);
        translate([0, 0, board_t - (sink_d - clear_d) / 2 + 0.02])
            cylinder(d1 = clear_d, d2 = sink_d, h = (sink_d - clear_d) / 2);
    }
}

module matrix_hardware(e = 0.05) mirror([0, 1, 0]) {
    for (p = matrix_screws) translate([p[0], p[1], 0.7]) cylinder(d = 1.2, h = seat);
    for (k = matrix_keys) translate(k) {
        translate([0, 0, e]) linear_extrude(seat - 2 * e)
            square(switch_cut - 2 * e, center = true);
        for (q = legs)
            translate([q[0], q[1], seat - e]) cylinder(d = leg[0], h = leg[1]);
    }
}

module boards() { socket_board(-1); socket_board(1); }
module touchpad_keepout(e = 0.05) {
    translate([0, 0, peak - pad_t + e]) linear_extrude(pad_t - e) touchpad_2d(-e);
    translate([0, 0, peak - pad_t - pad_parts]) linear_extrude(pad_parts)
        touchpad_2d(-2);
}

module centre_parts() { feather_keepout(); oled_keepout(); battery_keepout(); }
module bought() {
    switches_keepout(); sockets_keepout(); stabilisers_keepout();
    centre_parts(); touchpad_keepout();
}

// ---- finished look: keycaps, switches, touchpad and screen ----------------
module keycaps(travel = 0, legends = true, bodies = true)
    for (i = [0 : len(caps) - 1]) on_plate(caps[i])
        translate([0, 0, cap_height() - travel]) {
            if (bodies) color("#f4f4f2") cap_body(i);
            if (legends) color("#141414") translate([0, 0, 0.03]) legend(i);
        }

// switch housings above the plate, open around each stem
module switch_tops(e = 0.05) for (k = keys) on_plate(k) difference() {
    translate([0, 0, e]) linear_extrude(top_h - e) square(switch_top, center = true);
    translate([0, 0, -1]) linear_extrude(top_h + 6) square(top_open, center = true);
}

module stabiliser_tops(e = 0.05) for (k = stabs) on_plate(k) difference() {
    translate([0, 0, e]) linear_extrude(stab_top - e) stabiliser_2d(k[3], -0.3);
    for (s = [-1, 1]) translate([0, s * stab_spacing, -1])
        linear_extrude(stab_top + 3) square(top_open, center = true);
}

module rendered_keyboard() {
    color("#e6e6e3") render(convexity = 10) top_assembly();
    color("#e6e6e3") render(convexity = 10) bottom_lid();
    color("#101012") translate([0, 0, peak - 1]) linear_extrude(1.02) touchpad_2d();
    color("#0b0f12") translate([-window[0] / 2, oled_y - window[1] / 2, peak - 1])
        cube([window[0], window[1], 0.9]);
    color("#3a3a3c") { switch_tops(); stabiliser_tops(); }
    color("#b5322c") for (k = keys) on_plate(k)       // stems
        translate([0, 0, stem_show[2]]) linear_extrude(stem_show[3])
            square([stem_show[0], stem_show[1]], center = true);
    keycaps();
}

// ---- the parts of the assembly animation, in the finished keyboard's frame ----
// (python scripts/assembly.py exports these and builds the viewer)
wire_z = -seat - board_t + 0.1;      // a wire lies on the floor of its groove
module wire_of(s, pick) for (i = [0 : len(grooves) - 1])
    if (grooves[i][0] == s && pick(groove_nets[i]))
        translate([0, 0, wire_z]) linear_extrude(0.8) intersection() {
            groove_lines_2d(max(0.5, grooves[i][1] - 0.3), grooves[i][2]);
            translate([s > 0 ? board_inner : -board_inner - 200, -100]) square([200, 200]);
        }
module asm_wires(pick) for (s = [-1, 1])
    on_plate([s * ridge, 0, 0]) translate([-s * ridge, 0, 0]) wire_of(s, pick);
module asm_diodes() for (s = [-1, 1])
    on_plate([s * ridge, 0, 0]) translate([-s * ridge, 0, wire_z + 0.4])
        for (d = diodes) if (d[0] == s) translate([d[1], d[2], 0]) rotate(d[3]) {
            rotate([0, 90, 0]) cylinder(d = 1.8, h = 3.8, center = true, $fn = 20);
            rotate([0, 90, 0]) cylinder(d = 0.5, h = d[4] + 1.5, center = true, $fn = 8);
        }
// the striped end of each diode: it points to the row
module asm_diode_bands() for (s = [-1, 1])
    on_plate([s * ridge, 0, 0]) translate([-s * ridge, 0, wire_z + 0.4])
        for (d = diodes) if (d[0] == s) translate([d[1], d[2], 0]) rotate(d[3])
            translate([3.8 / 2 - 0.9, 0, 0]) rotate([0, 90, 0])
                cylinder(d = 2.05, h = 0.95, $fn = 20);
module asm_lid_screws() for (c = screws) translate([c[0], c[1], -0.4]) {
    cylinder(d = clear_d - 0.4, h = 14, $fn = 20);
    cylinder(d = sink_d - 0.4, h = 2.0 + 0.4, $fn = 24);
}
module asm_board_screws() for (p = board_screws) on_plate([p[0], p[1], 0])
    translate([0, 0, -seat - board_t - 0.4]) {
        cylinder(d = 2.2, h = board_t + seat - plate + 0.4, $fn = 16);
        cylinder(d = sink_d - 0.6, h = 1.4, $fn = 20);
    }
// ---- detailed models, for the animation only -----------------------------
// MX switch: bottom housing through the plate with pegs and post, smoked top
// housing above it, red cross stem, two metal pins.
module sw_body() for (k = keys) on_plate(k) {
    hull() {
        translate([0, 0, -seat]) linear_extrude(0.01) square(12.6, center = true);
        translate([0, 0, -seat + 1.2]) linear_extrude(0.01) square(13.9, center = true);
    }
    translate([0, 0, -seat + 1.2]) linear_extrude(seat - 1.2 - 0.2)
        square(13.9, center = true);
    for (s = [-1, 1]) translate([s * 6.9 - 0.3, -1.6, -plate - 1.8]) cube([0.6, 3.2, 1.8]);
    translate([0, 0, -seat - post[1]]) cylinder(d = post[0], h = post[1]);
    for (x = [-peg_x, peg_x]) translate([x, 0, -seat - peg[1]]) cylinder(d = peg[0], h = peg[1]);
}
module sw_top() for (k = keys) on_plate(k) difference() {
    hull() {
        linear_extrude(0.01) offset(r = 1) square(switch_top - 2, center = true);
        translate([0, 0, 1.2]) linear_extrude(0.01) offset(r = 1) square(switch_top - 2, center = true);
        translate([0, 0, top_h - 0.01]) linear_extrude(0.01)
            offset(r = 0.8) square(13.4 - 1.6, center = true);
    }
    translate([0, 0, -1]) linear_extrude(top_h + 6) square(top_open, center = true);
}
module sw_stem() for (k = keys) on_plate(k) {
    translate([0, 0, stem_show[2] - 3.2]) cylinder(d = 5.4, h = 3.21);
    translate([0, 0, stem_show[2]]) linear_extrude(stem_show[3]) {
        square([stem_show[0], 1.3], center = true);
        square([1.3, stem_show[1]], center = true);
    }
}
module sw_pins() for (k = keys) on_plate(k) for (q = legs)
    translate([q[0] - 0.7, q[1] - 0.2, -seat - leg[1]]) cube([1.4, 0.4, leg[1] + 1.2]);
module asm_stab_tops() for (k = stabs) on_plate(k) difference() {
    translate([0, 0, 0.05]) linear_extrude(stab_top - 0.05) stabiliser_2d(k[3], -0.3);
    for (s = [-1, 1]) translate([0, s * stab_spacing, -1])
        linear_extrude(stab_top + 3) square(top_open, center = true);
}

// Adafruit Feather nRF52840: dark board, headers, USB-C, module shield, JST.
fe_w = board_size[0]; fe_l = board_size[1];
fe_y0 = board_top - fe_l;
module header_cells() for (h = [[-1, 16, 6.35], [1, 12, 16.51]])
    translate([h[0] * 10.16, board_top - h[2] - (h[1] - 1) * 2.54, 0]) children(h);
module asm_feather_pcb() translate([0, 0, board_z]) {
    difference() {
        translate([-fe_w / 2, fe_y0, 0]) cube([fe_w, fe_l, 1.6]);
        for (x = [-1, 1], y = [fe_y0 + 2.5, board_top - 2.5])
            translate([x * (fe_w / 2 - 2.5), y, -1]) cylinder(d = 2.4, h = 4, $fn = 16);
    }
    for (h = [[-1, 16, 6.35], [1, 12, 16.51]])
        translate([h[0] * 10.16 - 1.27, board_top - h[2] - (h[1] - 1) * 2.54 - 1.27, 1.6])
            cube([2.54, h[1] * 2.54, 2.5]);
    translate([-2.5, fe_y0 + 20, 1.6]) cube([5, 4, 0.9]);     // flash chip
    translate([-7.5, board_top - 16, 1.6]) cube([3.5, 6, 2.3]);  // reset button
}
module asm_feather_metal() translate([0, 0, board_z]) {
    for (h = [[-1, 16, 6.35], [1, 12, 16.51]], i = [0 : h[1] - 1])
        translate([h[0] * 10.16 - 0.32, board_top - h[2] - i * 2.54 - 0.32, 4.0])
            cube([0.64, 0.64, 3.2]);
    hull() for (s = [-1, 1])      // USB-C shell, overhanging the board edge
        translate([s * 3.0, board_top - 6.0, 3.2]) rotate([-90, 0, 0]) cylinder(r = 1.6, h = 7.35, $fn = 24);
    translate([-7.6, fe_y0 + 2.6, 1.6]) cube([15.2, 11, 2.2]);   // radio module
}
jst_x = 4.9;                 // the Feather's battery socket and its plug
module asm_feather_jst() translate([jst_x - 3.75, board_top - 17, board_z + 1.6])
    cube([7.5, 6, 4.4]);

// LiPo pouch: rounded cell, flat sealed flange, two leads and a plug.
bat_y0 = battery_y - battery_size[1] / 2;
bat_cell = battery_size[1] - 6;
module asm_battery() {
    hull() {
        translate([0, bat_y0, lid + 0.5]) linear_extrude(cell_h - 1.0)
            offset(r = 1.5) translate([-battery_size[0] / 2 + 1.5, 1.5])
                square([battery_size[0] - 3, bat_cell - 3]);
        translate([0, bat_y0, lid + 0.05]) linear_extrude(cell_h - 0.1)
            offset(r = 0.8) translate([-battery_size[0] / 2 + 3, 3])
                square([battery_size[0] - 6, bat_cell - 6]);
    }
    translate([-battery_size[0] / 2 + 1, bat_y0 + bat_cell - 0.5, lid + cell_h / 2 - 0.25])
        cube([battery_size[0] - 2, 6.5, 0.5]);
}
// Two 18650 cells side by side in a tray, for the battery study (cell_h = 19.8).
cell_d = 18.6; cell_len = 65.2;
module asm_cells() for (s = [-1, 1])
    translate([s * (cell_d / 2 + 0.5), battery_y - cell_len / 2, lid + 1.2 + cell_d / 2])
        rotate([-90, 0, 0]) cylinder(d = cell_d, h = cell_len, $fn = 48);
module asm_cells_holder() {
    w = 2 * cell_d + 3.4; l = cell_len + 3.2;
    translate([-w / 2, battery_y - l / 2, lid - 0.01]) cube([w, l, 1.21]);
    for (y = [-1, 1]) translate([-w / 2, battery_y + y * (cell_len / 2 + 0.8) - 0.8, lid]) cube([w, 1.6, 11]);
    translate([-0.5, battery_y - l / 2, lid]) cube([1, l, 9]);
}
module tube(pts, d) for (i = [0 : len(pts) - 2]) hull() {
    translate(pts[i]) sphere(d = d, $fn = 10);
    translate(pts[i + 1]) sphere(d = d, $fn = 10);
}
// leads run out under the Feather, up past its edge and over it into the plug
bat_end = bat_y0 + battery_size[1];
zm = lid + cell_h / 2;
module asm_battery_red() tube([[1.2, bat_end - 0.5, zm], [1.2, 25, zm], [12.6, 25, zm],
    [12.6, 25, board_z + 3.0], [12.6, 22, board_z + 3.0], [jst_x + 1.3, 22, board_z + 3.0],
    [jst_x + 1.3, 20.5, board_z + 3.0]], 1.1);
module asm_battery_black() tube([[-1.2, bat_end - 0.5, zm], [-1.2, 26.6, zm], [13.8, 26.6, zm],
    [13.8, 26.6, board_z + 4.2], [13.8, 22, board_z + 4.2], [jst_x - 1.3, 22, board_z + 4.2],
    [jst_x - 1.3, 20.5, board_z + 4.2]], 1.1);
module asm_battery_jst() translate([jst_x - 2.5, board_top - 11, board_z + 1.8])
    cube([5, 4, 3.6]);

// OLED module: blue board under the plate, glass in the window.
module asm_oled_pcb() translate([-oled_size[0] / 2, oled_y - oled_size[1] / 2, peak - plate - oled_pcb])
    cube([oled_size[0], oled_size[1], oled_pcb - 0.02]);
module asm_oled_glass() translate([-5.7, oled_y - 15, peak - plate - 0.01])
    cube([11.4, 30, plate - 0.2]);
module asm_touchpad() translate([0, 0, peak - 1]) linear_extrude(1.02) touchpad_2d();

if (part == "render") rendered_keyboard();
else if (part == "top_left") side_flat(-1);
else if (part == "top_right") side_flat(1);
else if (part == "top_center") center_flat();
else if (part == "lid") bottom_lid();
else if (part == "board_left") board_flat(-1);
else if (part == "board_right") board_flat(1);
else if (part == "coupon_plate") coupon_plate();
else if (part == "coupon_board") coupon_board();
else if (part == "matrix_plate") matrix_plate();
else if (part == "matrix_board") matrix_board();
else if (part == "view") { }   // a file that includes this one draws its own
else if (part == "check_parts") {   // every pair must come out empty
    if (pair == 1)  pairwise() { top_assembly(); bought(); }
    if (pair == 2)  pairwise() { bottom_lid(); bought(); }
    if (pair == 3)  pairwise() {
        boards(); union() { switches_keepout(); stabilisers_keepout(); }
    }
    if (pair == 4)  pairwise() { boards(); sockets_keepout(); }
    if (pair == 5)  pairwise() { boards(); centre_parts(); }
    // parts that touch are moved 0.02 apart so contact faces do not count
    if (pair == 6)  pairwise() { translate([0, 0, 0.02]) top_assembly(); boards(); }
    if (pair == 7)  pairwise() { boards(); bottom_lid(); }
    if (pair == 8)  pairwise() { translate([0, 0, 0.02]) top_assembly(); bottom_lid(); }
    if (pair == 9)  pairwise() {
        union() { switches_keepout(); stabilisers_keepout(); } centre_parts();
    }
    if (pair == 10) pairwise() { feather_keepout(); oled_keepout(); }
    if (pair == 11) pairwise() { feather_keepout(); battery_keepout(); }
    if (pair == 12) pairwise() { sockets_keepout(); centre_parts(); }
    if (pair == 13) pairwise() { switches_keepout(); sockets_keepout(); }
    // the centre piece against each half
    if (pair == 14) pairwise() { top_center(); top_side(-1); }
    if (pair == 15) pairwise() { top_center(); top_side(1); }
    // keycaps pressed all the way down
    if (pair == 16) pairwise() {
        keycaps(travel = switch_travel, legends = false);
        union() { top_assembly(); switch_tops(); stabiliser_tops(); }
    }
    if (pair == 17) pairwise() { touchpad_keepout(); centre_parts(); }
    // the coupons put together, with what goes into them
    if (pair == 18) pairwise() {
        union() { coupon_plate(); translate([0, 0, seat + 0.02]) coupon_board(); }
        coupon_hardware();
    }
    // the 2 x 2 test pieces put together, with what goes into them
    if (pair == 20) pairwise() {
        union() { matrix_plate(); translate([0, 0, seat + 0.02]) matrix_board(); }
        matrix_hardware();
    }
    // its grooves: clear of the holes and screws
    if (pair == 21) linear_extrude(1) intersection() {
        union() { matrix_grooves_2d(); matrix_diodes_2d(); }
        union() {
            for (k = matrix_keys) translate(k) {
                circle(d = centre_d);
                for (x = [-peg_x, peg_x]) translate([x, 0]) circle(d = peg_d);
                for (q = pins) translate(q) circle(d = pin_d);
            }
            for (p = matrix_screws) translate(p) circle(d = sink_d + 0.2);
        }
    }
    // wire grooves: clear of the holes through the boards and of the screws,
    // and on the board all the way
    if (pair == 19) for (s = [-1, 1]) linear_extrude(1) {
        intersection() {
            union() { grooves_2d(s); diodes_2d(s); }
            union() {
                for (k = keys) if (k[0] * s > 0) translate([k[0], k[1]]) rotate(k[2]) {
                    circle(d = centre_d);
                    for (x = [-peg_x, peg_x]) translate([x, 0]) circle(d = peg_d);
                    for (q = pins) translate(q) circle(d = pin_d);
                }
                for (p = board_screws) if (p[0] * s > 0)
                    translate([p[0], p[1]]) circle(d = sink_d + 0.2);
                for (c = screws) if (c[0] * s > 0)      // seen on the unfolded plate
                    translate([s * (ridge + (abs(c[0]) - ridge) / cos(tilt)), c[1]])
                        circle(d = boss_d + 0.8);
            }
        }
        difference() {
            intersection() {
                union() { grooves_2d(s); diodes_2d(s); }
                translate([s > 0 ? board_inner + 0.3 : -board_inner - 200.3, -100])
                    square([200, 200]);
            }
            offset(delta = 0.01) board_2d(s);
        }
    }
}
else if (part == "asm_top_left") top_side(-1);
else if (part == "asm_top_right") top_side(1);
else if (part == "asm_top_center") top_center();
else if (part == "asm_lid") bottom_lid();
else if (part == "asm_board_left") socket_board(-1);
else if (part == "asm_board_right") socket_board(1);
else if (part == "asm_sockets") sockets_keepout();
else if (part == "asm_switch_body") sw_body();
else if (part == "asm_switch_tops") { sw_top(); asm_stab_tops(); }
else if (part == "asm_stems") sw_stem();
else if (part == "asm_pins") sw_pins();
else if (part == "asm_stabs") stabilisers_keepout();
else if (part == "asm_feather") asm_feather_pcb();
else if (part == "asm_feather_metal") asm_feather_metal();
else if (part == "asm_feather_jst") asm_feather_jst();
else if (part == "asm_battery") asm_battery();
else if (part == "asm_cells") asm_cells();
else if (part == "asm_cells_holder") asm_cells_holder();
else if (part == "asm_battery_red") asm_battery_red();
else if (part == "asm_battery_black") asm_battery_black();
else if (part == "asm_battery_jst") asm_battery_jst();
else if (part == "asm_oled_pcb") asm_oled_pcb();
else if (part == "asm_oled_glass") asm_oled_glass();
else if (part == "asm_touchpad") asm_touchpad();
else if (part == "asm_diodes") asm_diodes();
else if (part == "asm_diode_bands") asm_diode_bands();
else if (part == "asm_wires_cols") asm_wires(function(n) n[0] == "C");
else if (part == "asm_wires_r0") asm_wires(function(n) n == "R0");
else if (part == "asm_wires_r1") asm_wires(function(n) n == "R1");
else if (part == "asm_wires_r2") asm_wires(function(n) n == "R2");
else if (part == "asm_lid_screws") asm_lid_screws();
else if (part == "asm_board_screws") asm_board_screws();
else if (part == "asm_caps") keycaps(legends = false);
else if (part == "asm_legends") keycaps(bodies = false);
else if (part == "exploded") {
    color("slategray") render(convexity = 10) bottom_lid();
    color("darkorange") battery_keepout();
    color("royalblue") translate([0, 0, 12]) feather_keepout();
    color("seagreen") translate([0, 0, 32]) render(convexity = 10) boards();
    color("orchid") for (s = [-1, 1])
        translate([8 * s, 0, 62]) render(convexity = 10) top_side(s);
    color("plum") translate([0, 0, 74]) render(convexity = 10) top_center();
}
else {
    color("orchid") render(convexity = 10) { top_side(-1); top_side(1); }
    color("plum") render(convexity = 10) top_center();
    color("slategray") render(convexity = 10) bottom_lid();
    color("seagreen") render(convexity = 10) boards();
}
