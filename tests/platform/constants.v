// A very small block with constant outputs. It needs the tie cells and the smallest floorplan.
module constants (input a, b, output y, one, zero);
  assign y = a & b, one = 1'b1, zero = 1'b0;
endmodule
