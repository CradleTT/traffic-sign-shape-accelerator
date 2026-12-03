`timescale 1ns / 1ps

module LBuffer_WinGen #(
    parameter DATA_WIDTH = 4,       // Do rong bit diem anh
    parameter IMG_WIDTH  = 128      // So pixel / hang
)(
    input                         clk,
    input                         reset,
    input                         in_valid,  
    input   [DATA_WIDTH-1:0]      in_pixel,
    
    output  [DATA_WIDTH-1:0]      p00, p01, p02,
    output  [DATA_WIDTH-1:0]      p10, p11, p12,
    output  [DATA_WIDTH-1:0]      p20, p21, p22,
    // Bao cua so vua dich xong (latency 3 clock so voi in_valid: line buffer 2 + window 1)
    output reg                    win_valid
    );
    
    wire out_valid;
    wire [DATA_WIDTH-1:0] lb0_pixel, lb1_pixel, lb2_pixel;
    
    
    line_buffer_pool #(.DATA_WIDTH(DATA_WIDTH), .IMG_WIDTH(IMG_WIDTH))
                     line_buffer_pool(.clk(clk), .rst(reset), .in_valid(in_valid), .in_pixel(in_pixel), .out_valid(out_valid), 
                                      .lb0_pixel(lb0_pixel), .lb1_pixel(lb1_pixel), .lb2_pixel(lb2_pixel));
                                      
    window_generator_3x3 #(.DATA_WIDTH(DATA_WIDTH))
                         window_generator_3x3 (.clk(clk), .reset(reset), .win_en(out_valid), 
                                               .lb0_pixel(lb0_pixel), .lb1_pixel(lb1_pixel), .lb2_pixel(lb2_pixel),
                                               .p00(p00), .p01(p01), .p02(p02), 
                                               .p10(p10), .p11(p11), .p12(p12), 
                                               .p20(p20), .p21(p21), .p22(p22));

    // Valid cua cua so: tre 1 nhip so voi out_valid (window dich tren out_valid)
    always @(posedge clk or posedge reset) begin
        if (reset)
            win_valid <= 1'b0;
        else
            win_valid <= out_valid;
    end
    
endmodule
