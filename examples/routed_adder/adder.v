// An 8-bit adder. The tools choose the gates, place them, and draw the wires.
module adder8 (input [7:0] a, b, input ci, output [7:0] s, output co);
  assign {co, s} = a + b + ci;
endmodule
