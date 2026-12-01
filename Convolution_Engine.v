`timescale 1ns / 1ps

// APPROXIMATE MULTIPLIERLESS CONVOLUTION ENGINE - Gaussian Cross (tang 1 cua Stage 1)
// Kernel co dinh [0 1 0; 1 4 1; 0 1 0] / 8, chi dung dich bit va cong (0 DSP, khong co '*' hay '/'):
//     s = (p11 << 2) + p01 + p10 + p12 + p21       (0..120)
//     g = (s + 4) >> 3                             (lam tron, 0..15)
// Gia tri lon nhat (120 + 4) >> 3 = 15 nen khong the vuot [0, 15]: khong can mach bao hoa.
// Chi dung 5 diem anh cua cross mask (bo 4 goc p00, p02, p20, p22).
// Latency: 2 clock (tang 1: cay cong cap, tang 2: tong + dich). valid, x, y di kem du lieu.
module Convolution_Engine #(
    parameter DATA_WIDTH = 4,
    parameter X_WIDTH    = 7,
    parameter Y_WIDTH    = 7
)(
    input                       clk,
    input                       reset,
    input                       in_valid,
    input      [X_WIDTH-1:0]    in_x,         // Toa do tam cua so
    input      [Y_WIDTH-1:0]    in_y,
    input      [DATA_WIDTH-1:0] p01,          // Tren
    input      [DATA_WIDTH-1:0] p10,          // Trai
    input      [DATA_WIDTH-1:0] p11,          // Tam
    input      [DATA_WIDTH-1:0] p12,          // Phai
    input      [DATA_WIDTH-1:0] p21,          // Duoi
    output reg                  out_valid,
    output reg [X_WIDTH-1:0]    out_x,
    output reg [Y_WIDTH-1:0]    out_y,
    output reg [DATA_WIDTH-1:0] out_pixel     // Diem anh da lam muot
);

    // TANG 1: CAY CONG RUT GON (cap ngang, cap doc, tam dich trai 2 bit + hang so lam tron)
    reg [DATA_WIDTH:0]   sum_horizontal;   // p10 + p12
    reg [DATA_WIDTH:0]   sum_vertical;     // p01 + p21
    reg [DATA_WIDTH+2:0] center_x4;        // (p11 << 2) + 4
    reg                  v1;
    reg [X_WIDTH-1:0]    x1;
    reg [Y_WIDTH-1:0]    y1;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            sum_horizontal <= 0;
            sum_vertical   <= 0;
            center_x4      <= 0;
            v1             <= 1'b0;
            x1             <= 0;
            y1             <= 0;
        end else begin
            v1 <= in_valid;
            if (in_valid) begin
                sum_horizontal <= p10 + p12;
                sum_vertical   <= p01 + p21;
                center_x4      <= {p11, 2'b00} + 3'd4;   // Nhan 4 bang dich trai, cong 4 de lam tron
                x1             <= in_x;
                y1             <= in_y;
            end
        end
    end

    // TANG 2: TONG HOP VA CHIA 8 BANG DICH PHAI 3 BIT
    wire [DATA_WIDTH+2:0] raw_sum = sum_horizontal + sum_vertical + center_x4;   // 0..124

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            out_valid <= 1'b0;
            out_x     <= 0;
            out_y     <= 0;
            out_pixel <= 0;
        end else begin
            out_valid <= v1;
            if (v1) begin
                out_pixel <= raw_sum[DATA_WIDTH+2:3];   // >> 3
                out_x     <= x1;
                out_y     <= y1;
            end
        end
    end

endmodule
