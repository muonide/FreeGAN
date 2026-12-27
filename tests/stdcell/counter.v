// A small circuit that needs flip-flops and gates, for the test of the timing files.
module counter (input clk, input reset, output reg [3:0] count);
  always @(posedge clk)
    if (reset) count <= 0;
    else count <= count + 1;
endmodule
