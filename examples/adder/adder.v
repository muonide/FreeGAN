// The 8-bit adder of adder.cir with the names of the standard cells, for OpenSTA.
module full_adder (input a, b, ci, output s, co);
  wire n1, n2, n3, n4, n5, n6, n7;
  nor2_x1 g1 (.a(a),  .b(b),  .y(n1));
  nor2_x1 g2 (.a(a),  .b(n1), .y(n2));
  nor2_x1 g3 (.a(b),  .b(n1), .y(n3));
  nor2_x1 g4 (.a(n2), .b(n3), .y(n4));
  nor2_x1 g5 (.a(n4), .b(ci), .y(n5));
  nor2_x1 g6 (.a(n1), .b(n5), .y(co));
  nor2_x1 g7 (.a(n4), .b(n5), .y(n6));
  nor2_x1 g8 (.a(ci), .b(n5), .y(n7));
  nor2_x1 g9 (.a(n6), .b(n7), .y(s));
endmodule

module adder8 (input [7:0] a, b, input ci, output [7:0] s, output co);
  wire [8:0] c;
  assign c[0] = ci;
  assign co = c[8];
  full_adder bit0 (.a(a[0]), .b(b[0]), .ci(c[0]), .s(s[0]), .co(c[1]));
  full_adder bit1 (.a(a[1]), .b(b[1]), .ci(c[1]), .s(s[1]), .co(c[2]));
  full_adder bit2 (.a(a[2]), .b(b[2]), .ci(c[2]), .s(s[2]), .co(c[3]));
  full_adder bit3 (.a(a[3]), .b(b[3]), .ci(c[3]), .s(s[3]), .co(c[4]));
  full_adder bit4 (.a(a[4]), .b(b[4]), .ci(c[4]), .s(s[4]), .co(c[5]));
  full_adder bit5 (.a(a[5]), .b(b[5]), .ci(c[5]), .s(s[5]), .co(c[6]));
  full_adder bit6 (.a(a[6]), .b(b[6]), .ci(c[6]), .s(s[6]), .co(c[7]));
  full_adder bit7 (.a(a[7]), .b(b[7]), .ci(c[7]), .s(s[7]), .co(c[8]));
endmodule
