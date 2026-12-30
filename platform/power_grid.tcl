# The supply lines. A GaN gate draws current all the time, so they are wide.
#
# The two rails of a cell are 5.35 um wide. Two rows share them, so a rail is 10.7 um wide. Lines
# of 8 um on the thick metal4 cross all rows, and stacks of vias connect them to the rails.
add_global_connection -net vdd -pin_pattern {^vdd$} -power
add_global_connection -net gnd -pin_pattern {^gnd$} -ground
global_connect
set_voltage_domain -power vdd -ground gnd
define_pdn_grid -name grid -pins metal4
add_pdn_stripe -grid grid -layer metal1 -width 10.7 -followpins
add_pdn_stripe -grid grid -layer metal4 -width 8 -pitch 102.4 -spacing 43.2 -offset 25.6 \
  -extend_to_boundary
add_pdn_connect -grid grid -layers {metal1 metal4}
