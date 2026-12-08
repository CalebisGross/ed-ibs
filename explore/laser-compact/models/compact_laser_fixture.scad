// Compact laser ED-IBS study (OpenSCAD). Catalog dims where noted.
// Exploration only. Not manufacturing-ready.

chassis_od = 40;
chassis_id = 36;
chassis_len = 110;
insert_od = 25.4; // McMaster 9056K89 family 1.000 in OD [S]
insert_id = 23.62; // 0.930 in ID [S]
insert_len = 70;
prism_a = 5.0; // Edmund #49-424 [S]
prism_l = 20.64;
laser_d = 11.0; // Thorlabs CPS [S]
laser_l = 40.0;
bearing_od = 15; bearing_id = 10; bearing_w = 3; // McMaster 6700 [S]

module tube(od, id, h) {
  difference() {
    cylinder(h=h, r=od/2, $fn=96);
    translate([0,0,-1]) cylinder(h=h+2, r=id/2, $fn=96);
  }
}

tube(chassis_od, chassis_id, chassis_len);
translate([0,0,(chassis_len-insert_len)/2]) tube(insert_od, insert_id, insert_len);
translate([0,0,(chassis_len-prism_l)/2]) cube([prism_a, prism_a, prism_l], center=true);
for (a=[0,120,240]) rotate([0,0,a]) translate([7.5,0,-2])
  cylinder(h=laser_l, r=laser_d/2, $fn=48);
translate([0,0,(chassis_len-insert_len)/2+2]) tube(bearing_od, bearing_id, bearing_w);
translate([0,0,(chassis_len+insert_len)/2-bearing_w-2]) tube(bearing_od, bearing_id, bearing_w);
