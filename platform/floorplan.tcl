# Make the die and the rows for the cells.
#
# The command initialize_floorplan moves the first row up to a multiple of the row height, which
# leaves 46.4 um empty. This procedure starts the rows 9.6 um from the edge of the die, with space
# for the half of the lowest rail that is below the cells. Every second row is upside down, so that
# two rows share a rail.

proc make_floorplan { utilization } {
  set block [ord::get_db_block]
  foreach library [[ord::get_db] getLibs] {
    if { [$library findSite freegan] ne "NULL" } { set site [$library findSite freegan] }
  }
  set area 0.0
  foreach cell [$block getInsts] {
    set type [$cell getMaster]
    set area [expr $area + double([$type getWidth]) * [$type getHeight]]
  }
  set step [$site getWidth]
  set height [$site getHeight]
  set core [expr $area * 100 / $utilization]
  set rows [expr int(ceil(sqrt($core) / $height))]
  # A block needs one supply line of each kind, so its rows are at least 102.4 um wide.
  set sites [expr max(64, int(ceil($core / ($rows * $height) / $step)))]
  set edge [ord::microns_to_dbu 9.6]
  $block setDieArea [odb::Rect die 0 0 \
    [expr $sites * $step + 2 * $edge] [expr $rows * $height + 2 * $edge]]
  $block setCoreArea [odb::Rect core $edge $edge \
    [expr $edge + $sites * $step] [expr $edge + $rows * $height]]
  for { set i 0 } { $i < $rows } { incr i } {
    odb::dbRow_create $block "row_$i" $site $edge [expr $edge + $i * $height] \
      [expr $i % 2 ? {"MX"} : {"R0"}] HORIZONTAL $sites $step
  }
}
