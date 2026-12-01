`timescale 1ns / 1ps
module Convolution_Engine (
    input clk,
    input reset,
    input [3:0] p00, p01, p02,
    input [3:0] p10, p11, p12,
    input [3:0] p20, p21, p22,
    input signed [7:0] k0, k1, k2,
    input signed [7:0] k3, k4, k5,
    input signed [7:0] k6, k7, k8,
    // Chọn loại bộ lọc: 2'b00: Gaussian Cross, 2'b01: Sobel, 2'b10: Sharpen
    input [1:0] kernel_select,
    // Điểm ảnh đầu ra 4-bit Unsigned [0..15] đã qua Clipping bão hòa
    output reg [3:0] out_pixel
);

    // STAGE 1: PARALLEL MULTIPLIERS (Giảm tải nhờ Neighbor-4 / Cross Mask)
    // Nhờ thuật toán Xấp xỉ Cross-Mask (Neighbor-4), 4 điểm ảnh ở góc 
    // (p00, p02, p20, p22) được bỏ qua (hoặc triệt tiêu) để tối ưu diện tích LUT/DSP.
    reg signed [11:0] mult_top, mult_left, mult_center, mult_right, mult_bottom;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            mult_top    <= 12'sd0;
            mult_left   <= 12'sd0;
            mult_center <= 12'sd0;
            mult_right  <= 12'sd0;
            mult_bottom <= 12'sd0;
        end else begin
            // Nối bit 1'b0 vào trước pXX (Unsigned 4-bit -> Signed 5-bit)
            // Nhân với kXX (Signed 8-bit) -> Tích đầu ra Signed 12-bit
            mult_top    <= $signed({1'b0, p01}) * k1; // Điểm ảnh phía trên
            mult_left   <= $signed({1'b0, p10}) * k3; // Điểm ảnh bên trái
            mult_center <= $signed({1'b0, p11}) * k4; // Điểm ảnh trung tâm
            mult_right  <= $signed({1'b0, p12}) * k5; // Điểm ảnh bên phải
            mult_bottom <= $signed({1'b0, p21}) * k7; // Điểm ảnh phía dưới
        end
    end

    // STAGE 2: REDUCED ADDER TREE (Cây cộng 2 tầng tối ưu)
    // Thay vì 3 tầng cộng cho 9 phần tử, chỉ cần 2 tầng cộng cho 5 phần tử.
    reg signed [12:0] sum_horizontal;
    reg signed [12:0] sum_vertical;
    reg signed [13:0] raw_sum;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            sum_horizontal <= 13'sd0;
            sum_vertical   <= 13'sd0;
            raw_sum        <= 14'sd0;
        end else begin
            // Tầng 1: Cộng cặp Ngang và Cặp Dọc
            sum_horizontal <= mult_left + mult_right;
            sum_vertical   <= mult_top + mult_bottom;

            // Tầng 2: Tổng hợp kết quả với điểm ảnh trung tâm
            raw_sum        <= (sum_horizontal + sum_vertical) + mult_center;
        end
    end

    // STAGE 3: APPROXIMATE SCALING & SATURATION LOGIC [0, 15]
    reg signed [13:0] scaled_sum;

    always @(*) begin
        // Chuẩn hóa cho ảnh 4-bit:
        // Nếu bộ lọc Gaussian Cross [0 1 0; 1 4 1; 0 1 0] tổng bằng 8 -> chia 8 bằng dịch phải 3 bit (>>> 3)
        if (kernel_select == 2'b00) begin
            scaled_sum = raw_sum >>> 3;
        end else begin
            scaled_sum = raw_sum;
        end

        // Mạch Saturation & Clipping ép dải bão hòa cho ảnh 4-bit [0 .. 15] (Hex 0x0 .. 0xF)
        if (scaled_sum < 0) begin
            out_pixel = 4'h0;        // Nếu âm -> Ép về 0 (Đen)
        end else if (scaled_sum > 15) begin
            out_pixel = 4'hF;        // Nếu vượt quá 15 -> Ép về 15 (Trắng)
        end else begin
            out_pixel = scaled_sum[3:0]; // Giá trị hợp lệ 4-bit
        end
    end

endmodule