`timescale 1ns / 1ps

// INTEGRAL PROJECTION UNIT (Stage 2, parallel shape recognition)
// Nhan luong edge (valid, edge_pixel, x, y) theo thu tu raster, mot luot, khong luu frame edge:
//   P_H[y] = so pixel edge trong dong y  (bo dem dong, ghi vao mang khi het dong)
//   P_V[x] = so pixel edge trong cot x   (doc-cong-ghi mang; dong dau tien ghi de -> khong can xoa mang)
//   max_ph, max_pv = gia tri lon nhat cua hai hinh chieu (cap nhat ngay khi ghi)
// Sau frame_end, hardware_shape_decision doc mang qua cong rd_row / rd_col (doc bat dong bo, LUTRAM)
// de loc nen: chi giu dong/cot co P >= max >> TRIM_SHIFT.
// Chi dung bo cong va bo so sanh (0 DSP).
module integral_projection_unit #(
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT),
    parameter CNT_WIDTH  = 8,                  // Dem toi da 124 pixel / dong
    parameter X_LAST     = IMG_WIDTH - 3,      // Cot cuoi cua vung edge hop le
    parameter Y_FIRST    = 2                   // Dong dau cua vung edge hop le
)(
    input                       clk,
    input                       reset,
    input                       in_valid,
    input                       in_edge,
    input      [X_WIDTH-1:0]    in_x,
    input      [Y_WIDTH-1:0]    in_y,
    output reg [CNT_WIDTH-1:0]  max_ph,
    output reg [CNT_WIDTH-1:0]  max_pv,
    input      [Y_WIDTH-1:0]    rd_row,
    output     [CNT_WIDTH-1:0]  ph_out,
    input      [X_WIDTH-1:0]    rd_col,
    output     [CNT_WIDTH-1:0]  pv_out
);

    reg [CNT_WIDTH-1:0] ph [0:IMG_HEIGHT-1];   // Hinh chieu ngang P_H
    reg [CNT_WIDTH-1:0] pv [0:IMG_WIDTH-1];    // Hinh chieu doc P_V
    reg [CNT_WIDTH-1:0] row_cnt;               // So edge da gap trong dong hien tai

    integer i;
    initial begin
        for (i = 0; i < IMG_HEIGHT; i = i + 1) ph[i] = 0;
        for (i = 0; i < IMG_WIDTH;  i = i + 1) pv[i] = 0;
    end

    wire                 e       = in_edge;
    wire [CNT_WIDTH-1:0] row_sum = row_cnt + e;                               // Tong dong tinh ca pixel nay
    wire [CNT_WIDTH-1:0] col_sum = (in_y == Y_FIRST) ? {{(CNT_WIDTH-1){1'b0}}, e} : (pv[in_x] + e);

    // Ghi mang (khong reset, map vao LUTRAM)
    always @(posedge clk) begin
        if (in_valid) begin
            pv[in_x] <= col_sum;
            if (in_x == X_LAST)
                ph[in_y] <= row_sum;
        end
    end

    // Bo dem dong va gia tri lon nhat
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            row_cnt <= 0;
            max_ph  <= 0;
            max_pv  <= 0;
        end else if (in_valid) begin
            if (in_x == X_LAST) begin
                row_cnt <= 0;
                if (row_sum > max_ph) max_ph <= row_sum;
            end else begin
                row_cnt <= row_sum;
            end
            if (col_sum > max_pv) max_pv <= col_sum;
        end
    end

    assign ph_out = ph[rd_row];
    assign pv_out = pv[rd_col];

endmodule
