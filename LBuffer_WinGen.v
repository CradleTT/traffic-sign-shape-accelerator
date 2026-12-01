`timescale 1ns / 1ps

module LBuffer_WinGen(
    input                    clk,
    input                    reset,
    input                    in_valid,  
    input   [3:0]            in_pixel,
    
    output  [3:0] p00, p01, p02,
    output  [3:0] p10, p11, p12,
    output  [3:0] p20, p21, p22
    );
    
    wire out_valid;
    wire [3:0] lb0_pixel, lb1_pixel, lb2_pixel;
    
    
    line_buffer_pool line_buffer_pool(.clk(clk), .rst(reset), .in_valid(in_valid), .in_pixel(in_pixel), .out_valid(out_valid), 
                                      .lb0_pixel(lb0_pixel), .lb1_pixel(lb1_pixel), .lb2_pixel(lb2_pixel));
                                      
    window_generator_3x3 window_generator_3x3 (.clk(clk), .reset(reset), .win_en(out_valid), 
                                               .lb0_pixel(lb0_pixel), .lb1_pixel(lb1_pixel), .lb2_pixel(lb2_pixel),
                                               .p00(p00), .p01(p01), .p02(p02), 
                                               .p10(p10), .p11(p11), .p12(p12), 
                                               .p20(p20), .p21(p21), .p22(p22));
    
endmodule
