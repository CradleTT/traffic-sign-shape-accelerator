`timescale 1ns / 1ps

module TestLineBuffer();

    reg                  clk;
    reg                  rst;
    reg                  in_valid;  
    reg   [3:0] in_pixel;  
    
    reg [3:0] image_mem [0:16383];
    
    wire   out_valid; 
    wire  [3:0] lb0_pixel; 
    wire  [3:0] lb1_pixel; 
    wire  [3:0] lb2_pixel;

integer i;

always forever #10 clk = ~clk;

initial begin

$readmemh("Test.hex", image_mem);

clk = 0; rst = 0; in_valid = 0; in_pixel=0;
#10 rst = 1; #10 rst = 0;

    for (i = 0; i < 16384; i = i + 1) begin
        @(negedge clk);
        in_pixel = image_mem[i];
        in_valid = 1;
    end



end

line_buffer_pool uut ( clk, rst,
                       in_valid, in_pixel, out_valid, 
                       lb0_pixel,lb1_pixel,lb2_pixel);

endmodule
