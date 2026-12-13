// Flat steno keycaps for MX or Kailh Choc v1 switches (see switches.py). mm.
// A cap is modelled with its top face at z = 0 and hangs below it.
// Print face down: the legends are separate bodies for a second colour.
include <keycaps_data.scad>
include <switch_data.scad>

part = "plate_body"; // plate_body | plate_legend | one | pair_test | fit_test

/* [Shape] */
top_t = 1.4;        // thickness of the face
legend_d = 0.6;     // depth of the inlaid legend, 3 layers of 0.2
legend_size = 7.5;
legend_font = "Courier New:style=Bold";

/* [Choc fit: print fit_test first] */
prong = [1.18, 2.95];  // each of the two prongs, across x along
prong_gap = 5.7;       // between their centres
prong_h = 2.7;         // below the pad
prong_tip = 0.15;      // lead-in chamfer
pad = [8.0, 4.2, 0.3]; // rests on the stem, keeps the face off the switch
fit_prongs = [[1.12, 2.9], [1.18, 2.95], [1.24, 3.0]];  // 1, 2, 3 dots

/* [Walls round the switch] */
skirt_inner = 15.4;    // across; the switch housing is 15.0
skirt_wall = 0.8;
skirt_h = 2.8;         // below the face. Key up they end 0.5 above the housing,
                       // pressed 0.3 above the plate

/* [MX fit: print fit_test first] */
mx_slot = [1.32, 1.17];  // slot widths: the arm lying left-right, front-back
mx_fit = [[1.25, 1.10], [1.32, 1.17], [1.40, 1.25]];   // 1, 2, 3 dots
mx_arm = 4.2;            // length of both slots
mx_depth = 4.0;          // of the socket; the stem is 3.6 high
mx_boss = 5.6;           // diameter of the post round the socket
mx_under = 11.0;         // underside of the face above the plate top, key up:
                         // pressed it stays 0.4 above the switch housing

/* [Switch] */
stem_top = 5.8;        // Choc: above the plate top, key up
mx_stem_top = 10.2;    // MX
test_key = 5;          // part "one": which cap

mx = switch_type == "mx";
fit_sizes = mx ? mx_fit : fit_prongs;

// height of the face above the plate top with the key up
function cap_height() = mx ? mx_under + top_t : stem_top + pad[2] + top_t;

$fn = 40;

module shape(i, inset = 0) offset(delta = -inset) polygon(cap_outlines[i]);

module legend_2d(i) {
    mark = caps[i][6];
    size = mark == "*" || mark == "#" ? legend_size * 1.15 : legend_size;
    // the asterisk sits high in the font, bring it to the middle
    translate([0, mark == "*" ? -1.6 : 0])
        text(mark, size = size, font = legend_font, halign = "center", valign = "center");
}

module legend(i) translate([0, 0, -legend_d]) linear_extrude(legend_d) legend_2d(i);

// An MX stem: a post under the face with a cross-shaped socket in its end. The
// post's end rests on the switch slider, 3.6 below the top of its cross.
module mx_stem(slot) {
    length = mx_under - (mx_stem_top - 3.6);
    translate([0, 0, -length]) difference() {
        cylinder(d = mx_boss, h = length + 0.01);
        translate([0, 0, -0.01]) linear_extrude(mx_depth) {
            square([mx_arm, slot[0]], center = true);
            square([slot[1], mx_arm], center = true);
        }
    }
}

// One stem: a pad under the face with two prongs.
module choc_stem(prong) {
    translate([-pad[0] / 2, -pad[1] / 2, -pad[2]]) cube(pad + [0, 0, 0.01]);
    for (s = [-1, 1]) translate([s * prong_gap / 2, 0, -pad[2]]) {
        translate([-prong[0] / 2, -prong[1] / 2, -prong_h + prong_tip])
            cube([prong[0], prong[1], prong_h - prong_tip + 0.01]);
        hull() {
            translate([0, 0, -prong_h + prong_tip])
                cube([prong[0], prong[1], 0.01], center = true);
            translate([0, 0, -prong_h + 0.005]) cube(
                [prong[0] - 2 * prong_tip, prong[1] - 2 * prong_tip, 0.01], center = true);
        }
    }
}

module stem(size) if (mx) mx_stem(size); else choc_stem(size);

// One stem; two for a tall cap that sits on two switches; three for a tall cap
// on a switch and a stabiliser, whose own stems are turned a quarter round.
module stems(i, size) {
    if (caps[i][3] == 1) for (s = [-1, 1]) translate([0, s * pair_half]) stem(size);
    else stem(size);
    if (caps[i][3] == 2) for (s = [-1, 1])
        translate([0, s * stab_spacing]) rotate(90) stem(size);
}

// Walls that come down round the switch housing (one frame round both switches
// of a tall cap). They stop the cap tipping once the key starts to move.
module skirt(i) {
    size = [skirt_inner, skirt_inner + (caps[i][3] == 1 ? 2 * pair_half : 0)];
    translate([0, 0, -top_t - skirt_h]) linear_extrude(skirt_h + 0.01) intersection() {
        shape(i);
        difference() {
            offset(r = 1.5) square(size + 2 * [skirt_wall, skirt_wall] - [3, 3],
                                   center = true);
            offset(r = 0.4) square(size - [0.8, 0.8], center = true);
        }
    }
}

module cap_body(i, size = mx ? mx_slot : prong) difference() {
    union() {
        translate([0, 0, -top_t]) linear_extrude(top_t) shape(i);
        translate([0, 0, -top_t]) stems(i, size);
        if (!mx) skirt(i);     // an MX stem holds its cap steady by itself
    }
    legend(i);
}

// three single caps with different stem fits, marked with 1 to 3 dots
module fit_test() for (n = [0 : 2]) translate([(n - 1) * 22, 0, 0]) difference() {
    cap_body(test_key, fit_sizes[n]);
    for (d = [0 : n]) translate([(d - n / 2) * 2.4, 6.2, -0.6]) cylinder(d = 1.4, h = 1);
}

// all caps face down on the bed, in print positions
module plate(what) for (i = [0 : len(caps) - 1])
    translate([caps[i][7], caps[i][8], 0]) rotate([180, 0, 0]) {
        if (what == "body") cap_body(i);
        else legend(i);
    }

if (part == "plate_body") plate("body");
else if (part == "plate_legend") plate("legend");
else if (part == "one") rotate([180, 0, 0]) cap_body(test_key);
else if (part == "fit_test") rotate([180, 0, 0]) fit_test();
else if (part == "pair_test")           // the first tall cap, for the coupon
    rotate([180, 0, 0]) cap_body([for (i = [0 : len(caps) - 1]) if (caps[i][3] > 0) i][0]);
