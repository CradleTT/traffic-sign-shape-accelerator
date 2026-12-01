`timescale 1ns / 1ps

module window_generator_3x3 #(
    parameter DATA_WIDTH = 4   // Độ rộng bit điểm ảnh (4-bit Unsigned cho hệ thống xấp xỉ)
)(
    input  wire                  clk,
    input  wire                  reset,
    
    // Giao diện từ FSM Controller & Line Buffer Pool
    input  wire                  win_en,     // Tín hiệu kích hoạt dịch cửa sổ (out_valid từ Line Buffer Pool)
    input  wire [DATA_WIDTH-1:0] lb0_pixel,  // Luồng pixel từ Hàng 0 (i-2)
    input  wire [DATA_WIDTH-1:0] lb1_pixel,  // Luồng pixel từ Hàng 1 (i-1)
    input  wire [DATA_WIDTH-1:0] lb2_pixel,  // Luồng pixel từ Hàng 2 (i - hiện tại)
    
    // Giao diện kết xuất Ma trận Cửa sổ 3x3 cấp cho Convolution Engine
    output wire [DATA_WIDTH-1:0] p00, p01, p02,
    output wire [DATA_WIDTH-1:0] p10, p11, p12,
    output wire [DATA_WIDTH-1:0] p20, p21, p22
);

    // MẢNG THANH GHI DỊCH 3x3 (3x3 SHIFT REGISTER GRID)
    // Hàng 0: Trích xuất từ Line Buffer 0 (lb0_pixel)
    reg [DATA_WIDTH-1:0] r00, r01, r02;
    // Hàng 1: Trích xuất từ Line Buffer 1 (lb1_pixel)
    reg [DATA_WIDTH-1:0] r10, r11, r12;
    // Hàng 2: Trích xuất từ luồng trực tiếp / Line Buffer 2 (lb2_pixel)
    reg [DATA_WIDTH-1:0] r20, r21, r22;

    // LOGIC DỊCH MA TRẬN (REAL-TIME SLIDING WINDOW)

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            // Reset toàn bộ 9 ô nhớ ma trận về 0
            r00 <= {DATA_WIDTH{1'b0}}; r01 <= {DATA_WIDTH{1'b0}}; r02 <= {DATA_WIDTH{1'b0}};
            r10 <= {DATA_WIDTH{1'b0}}; r11 <= {DATA_WIDTH{1'b0}}; r12 <= {DATA_WIDTH{1'b0}};
            r20 <= {DATA_WIDTH{1'b0}}; r21 <= {DATA_WIDTH{1'b0}}; r22 <= {DATA_WIDTH{1'b0}};
        end else if (win_en) begin
            // Dịch chuyển dữ liệu từ phải sang trái (Cột mới nạp vào Cột 2)
            // Hàng 0
            r00 <= r01;
            r01 <= r02;
            r02 <= lb0_pixel;

            // Hàng 1
            r10 <= r11;
            r11 <= r12;
            r12 <= lb1_pixel;

            // Hàng 2
            r20 <= r21;
            r21 <= r22;
            r22 <= lb2_pixel;
        end
    end

    // ÁNH XẠ ĐẦU RA CHO BỘ TÍNH CONVOLUTION ENGINE
    assign p00 = r00; assign p01 = r01; assign p02 = r02;
    assign p10 = r10; assign p11 = r11; assign p12 = r12;
    assign p20 = r20; assign p21 = r21; assign p22 = r22;

endmodule