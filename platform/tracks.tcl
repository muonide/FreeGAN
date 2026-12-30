# The routing grid. It starts at the lower left corner of the die. The LEF file of the cells has
# their pins on the same grid.
foreach layer {metal1 metal2 metal3} {
  make_tracks $layer -x_offset 0.8 -x_pitch 1.6 -y_offset 0.8 -y_pitch 1.6
}
make_tracks metal4 -x_offset 0.8 -x_pitch 3.2 -y_offset 0.8 -y_pitch 3.2
