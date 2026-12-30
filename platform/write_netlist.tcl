# Write the placed cells as a SPICE netlist for LVS.

proc write_netlist { path library } {
  # The order of the pins comes from the netlist of the cells.
  set file [open $library]
  foreach line [split [read $file] "\n"] {
    if { [lindex $line 0] eq ".subckt" } { set pins([lindex $line 1]) [lrange $line 2 end] }
  }
  close $file

  set block [ord::get_db_block]
  set ports {}
  foreach port [$block getBTerms] { lappend ports [$port getName] }
  set file [open $path w]
  puts $file "* [$block getName]. Made by OpenROAD and platform/write_netlist.tcl."
  puts $file ".include $library"
  puts $file ".subckt [$block getName]"
  foreach port [lsort -dictionary $ports] { puts $file "+ [spice_name $port]" }
  puts $file "+ sub"
  foreach cell [$block getInsts] {
    set type [[$cell getMaster] getName]
    if { ![info exists pins($type)] } { continue } ;# A filler has no transistors.
    set nets {}
    foreach pin $pins($type) {
      set net NULL
      if { $pin ne "sub" } { set net [[$cell findITerm $pin] getNet] }
      if { $pin eq "sub" } {
        lappend nets sub
      } elseif { $net eq "NULL" } {
        lappend nets "open_[spice_name [$cell getName]]_$pin"
      } else {
        lappend nets [spice_name [$net getName]]
      }
    }
    puts $file "X[spice_name [$cell getName]] $nets $type"
  }
  puts $file ".ends"
  close $file
}

# A bracket is not safe in a SPICE name: a[3] becomes a_3_.
proc spice_name { name } {
  return [string map {\\ "" \[ _ \] _ / . $ _} $name]
}
