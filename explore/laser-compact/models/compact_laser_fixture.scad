// Scaled compact laser ED-IBS study (OpenSCAD twin). Pass 2.
// Caleb Dec 7, 2026 approved scaling this laser variant.
// Catalog dims where noted. Placeholders labeled in CadQuery model notes.

chassis_od = 31.75; // 1.250 in [S/T]
chassis_id = 29.261;
chassis_len = 105;
barrel_od = 14; barrel_id = 11; barrel_len = 48; barrel_z = 42;
prism_a = 5.0; prism_l = 20.64; // Edmund #49-424 [S]
laser_d = 11.0; laser_l = 36.0; // clipped from catalog 40 [S/T]
bearing_od = 13; bearing_id = 6; bearing_w = 3.5;
shaft_d = 6; shaft_l = 40; shaft_z = 46;
balance_od = 30; balance_id = 17; balance_h = 4;

module tube(od, id, h) {
  difference() {
    cylinder(h=h, r=od/2, $fn=96);
    translate([0,0,-1]) cylinder(h=h+2, r=id/2, $fn=96);
  }
}

tube(chassis_od, chassis_id, chassis_len);
translate([0,0,barrel_z]) tube(barrel_od, barrel_id, barrel_len);
translate([0,0,shaft_z]) cylinder(h=shaft_l, r=shaft_d/2, $fn=48);
translate([0,0,(chassis_len-prism_l)/2]) cube([prism_a, prism_a, prism_l], center=true);
for (a=[0,120,240]) rotate([0,0,a]) translate([14.5/sqrt(3),0,4])
  cylinder(h=laser_l, r=laser_d/2, $fn=48);
translate([0,0,shaft_z+2]) tube(bearing_od, bearing_id, bearing_w);
translate([0,0,shaft_z+shaft_l-bearing_w-2]) tube(bearing_od, bearing_id, bearing_w);
translate([0,0,barrel_z+22]) tube(balance_od, balance_id, balance_h);
