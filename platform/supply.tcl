# Report the voltage drop of one supply net. The current enters each metal4 strap at its lower end,
# as it does when a wide wire below the block connects the straps.

proc report_supply { net voltage sources } {
  set scale [expr double([[ord::get_db_block] getDbUnitsPerMicron])]
  set file [open $sources w]
  foreach wire [[[ord::get_db_block] findNet $net] getSWires] {
    foreach box [$wire getWires] {
      if { [$box isVia] || [[$box getTechLayer] getName] ne "metal4" } { continue }
      set x [expr ([$box xMin] + [$box xMax]) / 2 / $scale]
      set y [expr [$box yMin] / $scale]
      puts $file "$x,[expr $y + 4],8,$voltage"
    }
  }
  close $file
  set_pdnsim_net_voltage -net $net -voltage $voltage
  analyze_power_grid -net $net -vsrc $sources -enable_em
}
