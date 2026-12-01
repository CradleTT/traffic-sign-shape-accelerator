`timescale 1ns / 1ps

module Test_LBuffWinGen();

    reg                  clk;
    reg                  reset;
    reg                  in_valid;  
    reg [3:0]            in_pixel;  
    
    reg [3:0] image_mem [0:16383];
    
    wire  [3:0] p00, p01, p02;
    wire  [3:0] p10, p11, p12;
    wire  [3:0] p20, p21, p22;

integer i;

always forever #10 clk = ~clk;

initial begin

$readmemh("Test.hex", image_mem);

clk = 0; reset = 0; in_valid = 0; in_pixel=0;
#10 reset = 1; #10 reset = 0;

    for (i = 0; i < 16384; i = i + 1) begin
        @(negedge clk);
        in_pixel = image_mem[i];
        in_valid = 1;
    end



end

LBuffer_WinGen uut (   clk, reset, in_valid, in_pixel, 
                       p00, p01, p02, p10, p11, p12, p20, p21, p22);

endmodule