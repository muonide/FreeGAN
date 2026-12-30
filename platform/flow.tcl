# Place and route one block with OpenROAD. place_and_route.py runs this script, and sets:
#   platform, cells, library, netlist, top, out, utilization, clock, period

read_lef $platform/freegan.tlef
read_lef $cells/freegan_stdcell.lef
read_liberty $library
read_verilog $netlist
link_design $top

# --- Timing constraints. Each output drives one more gate.

if { $clock ne "" } {
  create_clock -name $clock -period $period [get_ports $clock]
  set inputs [all_inputs -no_clocks]
  # The circuits around the block use the same clock, so their signals change after its edge.
  set margin [expr 0.2 * $period]
} else {
  create_clock -name reference -period $period
  set inputs [all_inputs]
  set margin 0
}
set_input_delay $margin -clock [all_clocks] $inputs
set_output_delay $margin -clock [all_clocks] [all_outputs]
set_input_transition 0.4 [all_inputs]
set_load 0.1 [all_outputs]

# --- Floorplan. source floorplan.tcl draws the rows for the cells.

source $platform/floorplan.tcl
make_floorplan $utilization
source $platform/tracks.tcl
insert_tiecells tieh_x1/y -prefix tieh_
insert_tiecells tiel_x1/y -prefix tiel_
source $platform/power_grid.tcl
pdngen

# --- Placement

source $platform/wire_rc.tcl
place_pins -hor_layers metal3 -ver_layers metal2
global_placement -density [expr min(1.0, $utilization / 100.0 + 0.1)]
place_pins -hor_layers metal3 -ver_layers metal2
estimate_parasitics -placement
repair_design
if { $clock ne "" } {
  clock_tree_synthesis -buf_list {buf_x2 buf_x4} -root_buf buf_x4
  set_propagated_clock [all_clocks]
}
detailed_placement
if { $clock ne "" } {
  estimate_parasitics -placement
  # Each gate draws a current, so use the smaller buffer.
  set_dont_use buf_x4
  repair_timing -hold
  detailed_placement
}
check_placement -verbose

# --- Routing

set_routing_layers -signal metal2-metal4 -clock metal2-metal4
global_route -guide_file $out/$top.guide
detailed_route -output_drc $out/$top.route_errors -verbose 0
filler_placement {fill_x8 fill_x4 fill_x2 fill_x1}
global_connect
check_placement

# --- Results

write_def $out/$top.def
write_verilog $out/$top.v
write_db $out/$top.odb
set_extraction_rules_file $platform/freegan.rules
extract_parasitics -lef_res
write_spef $out/$top.spef
read_spef $out/$top.spef
puts "== area"
report_design_area
report_cell_usage
puts "== timing"
report_checks -path_delay max -digits 2
if { $clock ne "" } { report_checks -path_delay min -digits 2 }
puts "== power"
report_power
source $platform/supply.tcl
foreach {net volt} {vdd 5 gnd 0} {
  puts "== supply $net"
  report_supply $net $volt $out/$top.sources_$net
}

# The netlist for LVS. Each cell of the library has the pins inputs, outputs, vdd, gnd, and sub.
source $platform/write_netlist.tcl
write_netlist $out/$top.cir $cells/freegan_stdcell.cir
exit
