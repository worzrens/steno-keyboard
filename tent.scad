// Tented "prism" case: flat centre ridge (OLED over Feather over battery) and
// two sloped key plates with MX hotswap sockets. Units: mm. Data from tent.py.
//
// Under each half a "socket board" holds the Kailh sockets 5 mm below the plate
// top. It screws to standoffs under the plate, and a pillar on the lid sits
// under every socket so that pushing a switch in cannot push the socket out.
include <tent_data.scad>

part = "assembly"; // top | lid | board_left | board_right | coupon_plate |
                   // coupon_board | assembly | exploded | check_parts
pair = 1;          // check_parts only: which pair, 1-14

/* [Case] */
lid = 1.6;
plate = 1.5;
wall = 1.6;

/* [Centre stack] */
cell_h = 9.0;                       // battery thickness
board_z = lid + cell_h + 1.0;       // underside of the Feather
feather_h = 7.2;
oled_pcb = 1.2;
window = [11.8, 30.5];              // OLED glass opening: measure your module
usb_opening = [12.5, 7.0];
usb_height = 3.0;

/* [Hotswap: measure your sockets and print the coupon] */
seat = 5.0;                         // plate top to the top of the socket board
socket_t = 1.8;                     // socket body thickness
pocket_depth = socket_t + 0.05;
board_t = 1.6 + pocket_depth;
socket_fit = 0.1;                   // clearance around the socket pocket
pin_d = 3.0;
centre_d = 4.1;
peg_d = 1.9;
diode_groove = [9, 2.2, 1.4];       // recess for the matrix diode
board_inner = 14.5;                 // keeps the boards off the centre stack
standoff_d = 4.6;
pillar_d = 3.8;
wire_gap = 1.2;                     // lid to board at the outer edge

/* [Fit] */
switch_cut = 14.0;
stab_cut = [6.75, 12.3];
stab_spacing = 11.94;
stab_shift = 0.62;
boss_d = 5.0;
pilot_d = 1.7;
pilot_depth = 6.0;
clear_d = 2.3;
sink_d = 4.2;

$fn = 40;
// ridge height: tall enough for the stack, and for the outermost switch pins
stack_top = board_z + feather_h + 0.5 + oled_pcb + plate;
pins_top = lid + wire_gap + (seat + board_t) * cos(tilt) + (reach + 9 - ridge) * sin(tilt);
peak = max(stack_top, pins_top);
side = max([for (p = outline) abs(p[0])]) + 1;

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

module switch_2d(k) {
    square(switch_cut, center = true);
    if (k[3] > 0)
        rotate(k[3] == 1 ? 90 : 0)
            for (s = [-1, 1])
                translate([s * stab_spacing, stab_shift]) square(stab_cut, center = true);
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
            translate([0, 0, -plate - 1]) linear_extrude(plate + 2) switch_2d(k);
        for (s = board_screws) on_plate([s[0], s[1], 0])
            translate([0, 0, -seat - 0.01]) cylinder(d = pilot_d, h = seat - 0.6);
        for (s = screws) translate([s[0], s[1], lid - 0.01])
            cylinder(d = pilot_d, h = pilot_depth);
        translate([0, oled_y, peak - plate - 1])
            linear_extrude(plate + 2) square(window, center = true);
        translate([0, board_top, board_z + usb_height])
            rotate([-90, 0, 0]) translate([0, 0, -2])
                linear_extrude(8) offset(r = 1.5)
                    square([usb_opening[0] - 3, usb_opening[1] - 3], center = true);
    }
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

// Kailh CPG151101S11 outline with its solder tabs, from the KiCad footprint
// (daprice/keyswitches.pretty), seen from above with the pins towards the back.
module socket_2d(grow = 0) offset(delta = grow) union() {
    polygon([[-6.35, 0.635], [-2.46, 0.635], [-1.2, 1.0], [-0.35, 1.75], [0, 2.54],
             [5.08, 2.54], [5.08, 6.985], [-3.81, 6.985], [-5.1, 6.65],
             [-6.0, 5.75], [-6.35, 4.445]]);
    translate([5.0, 3.6]) square([2.9, 2.95]);      // right tab
    translate([-9.1, 1.05]) square([2.85, 2.95]);   // left tab
}

module socket_holes() {   // switch legs, through the board
    circle(d = centre_d);
    for (x = [-5.08, 5.08]) translate([x, 0]) circle(d = peg_d);
    translate([2.54, 5.08]) circle(d = pin_d);
    translate([-3.81, 2.54]) circle(d = pin_d);
}

// Outline of one board before folding; s = -1 left, +1 right.
module board_2d(s) intersection() {
    offset(delta = -(wall + 0.8)) polygon(plate_outline);
    hull() for (k = keys) if (k[0] * s > 0)
        translate([k[0], k[1]]) rotate(k[2]) translate([-10, -9]) square([19.5, 18]);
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
            translate([-diode_groove[0] / 2, -4 - diode_groove[1] / 2,
                       -seat - board_t - 0.01])
                cube(diode_groove);
        }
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

module socket_pillars() intersection() {
    union() for (k = keys) {
        s = k[0] > 0 ? 1 : -1;
        // socket centre in plate coordinates, then seen from above
        u = k[0] - 4.8 * sin(k[2]);
        v = k[1] + 4.8 * cos(k[2]);
        x = s * ridge + (u - s * ridge) * cos(tilt) - s * (seat + board_t) * sin(tilt);
        translate([x, v, lid - 0.01]) cylinder(d = pillar_d, h = 60);
    }
    // lower the ridge by the same amount, or the profile folds over itself
    under_surface((seat + board_t + 0.1) / cos(tilt),
                  (seat + board_t + 0.1) / cos(tilt));
}

module bottom_lid() {
    difference() {
        union() {
            socket_pillars();
            linear_extrude(lid) footprint();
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

module switches_keepout(e = 0.05) {
    for (k = keys) on_plate(k) {
        translate([0, 0, -seat + e]) linear_extrude(seat - plate - 2 * e)
            square(switch_cut - 2 * e, center = true);
        translate([0, 0, -seat - 3.0]) cylinder(d = 3.8, h = 3.0 - e);   // centre post
        for (q = [[2.54, 5.08], [-3.81, 2.54]])                          // metal legs
            translate([q[0], q[1], -seat - 3.3]) cylinder(d = 1.4, h = 3.3 - e);
    }
}

module stabilisers_keepout(e = 0.05) {
    for (k = keys) if (k[3] > 0) on_plate(k)
        rotate(k[3] == 1 ? 90 : 0) for (s = [-1, 1])
            translate([s * stab_spacing, stab_shift, -seat + e])
                linear_extrude(seat - plate - 2 * e)
                    square([stab_cut[0] - 2 * e, stab_cut[1] - 2 * e], center = true);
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

module boards() { socket_board(-1); socket_board(1); }
module centre_parts() { feather_keepout(); oled_keepout(); battery_keepout(); }
module bought() {
    switches_keepout(); stabilisers_keepout(); sockets_keepout(); centre_parts();
}

if (part == "top") top_shell();
else if (part == "lid") bottom_lid();
else if (part == "board_left") board_flat(-1);
else if (part == "board_right") board_flat(1);
else if (part == "coupon_plate") difference() {      // one switch + one 2u key
    union() {
        translate([-13, -11, 0]) cube([66, 22, plate]);
        for (x = [-11, 11, 18]) translate([x, -8.5, plate - 0.05])
            cylinder(d = standoff_d, h = seat - plate + 0.05);
    }
    translate([0, 0, -1]) linear_extrude(plate + 2) switch_2d([0, 0, 0, 0]);
    translate([30, 0, -1]) linear_extrude(plate + 2) switch_2d([0, 0, 0, 2]);
    for (x = [-11, 11, 18]) translate([x, -8.5, 0.6]) cylinder(d = pilot_d, h = seat);
}
else if (part == "coupon_board") difference() {      // pockets face up
    translate([-13, -11, 0]) cube([66, 22, board_t]);
    for (x = [0, 30]) translate([x, 0, 0]) mirror([0, 1, 0]) {
        translate([0, 0, -1]) linear_extrude(board_t + 2) socket_holes();
        translate([0, 0, board_t - pocket_depth])
            linear_extrude(pocket_depth + 0.1) socket_2d(socket_fit);
        translate([-diode_groove[0] / 2, -4 - diode_groove[1] / 2,
                   board_t - diode_groove[2]]) cube(diode_groove + [0, 0, 0.1]);
    }
    for (x = [-11, 11, 18]) translate([x, 8.5, -0.01]) {
        cylinder(d = clear_d, h = board_t + 1);
        translate([0, 0, board_t - (sink_d - clear_d) / 2 + 0.02])
            cylinder(d1 = clear_d, d2 = sink_d, h = (sink_d - clear_d) / 2);
    }
}
else if (part == "check_parts") {   // every pair must come out empty
    if (pair == 1)  pairwise() { top_shell(); bought(); }
    if (pair == 2)  pairwise() { bottom_lid(); bought(); }
    if (pair == 3)  pairwise() { boards(); switches_keepout(); }
    if (pair == 4)  pairwise() { boards(); stabilisers_keepout(); }
    if (pair == 5)  pairwise() { boards(); sockets_keepout(); }
    if (pair == 6)  pairwise() { boards(); centre_parts(); }
    // parts that touch are moved 0.02 apart so contact faces do not count
    if (pair == 7)  pairwise() { translate([0, 0, 0.02]) top_shell(); boards(); }
    if (pair == 8)  pairwise() { boards(); bottom_lid(); }
    if (pair == 9)  pairwise() { translate([0, 0, 0.02]) top_shell(); bottom_lid(); }
    if (pair == 10) pairwise() { switches_keepout(); centre_parts(); }
    if (pair == 11) pairwise() { feather_keepout(); oled_keepout(); }
    if (pair == 12) pairwise() { feather_keepout(); battery_keepout(); }
    if (pair == 13) pairwise() { sockets_keepout(); centre_parts(); }
    if (pair == 14) pairwise() { stabilisers_keepout(); switches_keepout(); }
}
else if (part == "exploded") {
    color("slategray") render(convexity = 10) bottom_lid();
    color("darkorange") battery_keepout();
    color("royalblue") translate([0, 0, 12]) feather_keepout();
    color("seagreen") translate([0, 0, 32]) render(convexity = 10) boards();
    color("orchid") translate([0, 0, 62]) render(convexity = 10) top_shell();
}
else {
    color("orchid") render(convexity = 10) top_shell();
    color("slategray") render(convexity = 10) bottom_lid();
    color("seagreen") render(convexity = 10) boards();
}
