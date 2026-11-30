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
                   // board_right | coupon_plate | coupon_board | assembly |
                   // exploded | render | check_parts
pair = 1;          // check_parts only: which pair, 1-19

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
        for (s = board_screws) on_plate([s[0], s[1], 0])
            translate([0, 0, -seat - 0.01]) cylinder(d = pilot_d, h = seat - 0.6);
        for (s = screws) translate([s[0], s[1], lid - 0.01])
            cylinder(d = pilot_d, h = pilot_depth);
        centre_openings();
    }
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

// The room inside the walls for a board of one half. A board deeper than the
// Choc one lies further towards the ridge under the slope, so the edges that
// face the ridge are held back by that much.
board_shift = max(0, (seat + board_t - 5.65) * sin(tilt));
module inside(inset, s) intersection() {
    offset(delta = -inset) polygon(plate_outline);
    translate([s * board_shift, 0]) offset(delta = -inset) polygon(plate_outline);
}

// Outline of one board before folding; s = -1 left, +1 right.
module board_2d(s) intersection() {
    union() {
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

module bottom_lid() {
    difference() {
        union() {
            socket_pillars();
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
     edge = peak - (side - 1 - ridge) * tan(tilt));

// ---- test coupons: a two-switch key ----------------------------------------
// Printed key side down, so seen from underneath: front and back swap, as they
// do for the top halves.
module coupon_plate() mirror([0, 1, 0]) difference() {
    union() {
        translate([-13, -24, 0]) cube([66, 42, plate]);
        for (p = coupon_screws) translate([p[0], p[1], plate - 0.05])
            cylinder(d = standoff_d, h = seat - plate + 0.05);
    }
    for (y = [-pair_half, pair_half]) translate([30, y, -1])
        linear_extrude(plate + 2) square(switch_cut, center = true);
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
    for (y = [-pair_half, pair_half]) translate([30, -y, 0]) mirror([0, 1, 0]) {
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
    for (y = [-pair_half, pair_half]) translate([30, y, 0]) {
        translate([0, 0, e]) linear_extrude(seat - 2 * e)
            square(switch_cut - 2 * e, center = true);
        for (q = legs)
            translate([q[0], -q[1], seat - e]) cylinder(d = leg[0], h = leg[1]);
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
    switches_keepout(); sockets_keepout(); centre_parts();
    touchpad_keepout();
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

module rendered_keyboard() {
    color("#e6e6e3") render(convexity = 10) top_assembly();
    color("#e6e6e3") render(convexity = 10) bottom_lid();
    color("#101012") translate([0, 0, peak - 1]) linear_extrude(1.02) touchpad_2d();
    color("#0b0f12") translate([-window[0] / 2, oled_y - window[1] / 2, peak - 1])
        cube([window[0], window[1], 0.9]);
    color("#3a3a3c") switch_tops();
    color("#b5322c") for (k = keys) on_plate(k)       // stems
        translate([0, 0, stem_show[2]]) linear_extrude(stem_show[3])
            square([stem_show[0], stem_show[1]], center = true);
    keycaps();
}

if (part == "render") rendered_keyboard();
else if (part == "top_left") side_flat(-1);
else if (part == "top_right") side_flat(1);
else if (part == "top_center") center_flat();
else if (part == "lid") bottom_lid();
else if (part == "board_left") board_flat(-1);
else if (part == "board_right") board_flat(1);
else if (part == "coupon_plate") coupon_plate();
else if (part == "coupon_board") coupon_board();
else if (part == "check_parts") {   // every pair must come out empty
    if (pair == 1)  pairwise() { top_assembly(); bought(); }
    if (pair == 2)  pairwise() { bottom_lid(); bought(); }
    if (pair == 3)  pairwise() { boards(); switches_keepout(); }
    if (pair == 4)  pairwise() { boards(); sockets_keepout(); }
    if (pair == 5)  pairwise() { boards(); centre_parts(); }
    // parts that touch are moved 0.02 apart so contact faces do not count
    if (pair == 6)  pairwise() { translate([0, 0, 0.02]) top_assembly(); boards(); }
    if (pair == 7)  pairwise() { boards(); bottom_lid(); }
    if (pair == 8)  pairwise() { translate([0, 0, 0.02]) top_assembly(); bottom_lid(); }
    if (pair == 9)  pairwise() { switches_keepout(); centre_parts(); }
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
        union() { top_assembly(); switch_tops(); }
    }
    if (pair == 17) pairwise() { touchpad_keepout(); centre_parts(); }
    // the coupons put together, with what goes into them
    if (pair == 18) pairwise() {
        union() { coupon_plate(); translate([0, 0, seat + 0.02]) coupon_board(); }
        coupon_hardware();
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
