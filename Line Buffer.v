module line_buffer_pool #(
    parameter DATA_WIDTH = 4,       // Độ rộng bit điểm ảnh (8-bit grayscale)
    parameter IMG_WIDTH  = 128      // Kích thước chiều rộng của ảnh (số pixel / hàng)
)(
    input  wire                  clk,
    input  wire                  rst,
    input  wire                  in_valid,  // Tín hiệu báo dữ liệu vào hợp lệ
    input  wire [DATA_WIDTH-1:0] in_pixel,  // Luồng điểm ảnh mới nhất từ bộ nhớ RAM
    
    output reg                   out_valid, // Tín hiệu báo 3 dòng đầu ra đồng bộ hợp lệ
    output wire [DATA_WIDTH-1:0] lb0_pixel, // Điểm ảnh thuộc hàng (i - 2)
    output wire [DATA_WIDTH-1:0] lb1_pixel, // Điểm ảnh thuộc hàng (i - 1)
    output wire [DATA_WIDTH-1:0] lb2_pixel  // Điểm ảnh thuộc hàng i (Trực tiếp)
);

    // Bộ đếm địa chỉ đọc / ghi cho 2 Line Buffer
    reg [$clog2(IMG_WIDTH)-1:0] ptr; // Lấy giá trị làm tròn lên của logarit cơ số 2

    // Quản lý con trỏ xoay vòng dòng ảnh
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            ptr <= 0;
        end else if (in_valid) begin
            if (ptr == IMG_WIDTH - 1)
                ptr <= 0;
            else
                ptr <= ptr + 1'b1;
        end
    end

    // Line Buffer 1: Lưu giữ hàng điểm ảnh (i - 1)
    // Nhận dữ liệu directly từ luồng in_pixel
    line_buffer_ram #(
        .DATA_WIDTH(DATA_WIDTH),
        .DEPTH(IMG_WIDTH)
    ) lb1_inst (
        .clk  (clk),
        .ce   (in_valid),
        .addr (ptr),
        .din  (in_pixel),
        .dout (lb1_pixel)
    );

    // Line Buffer 0: Lưu giữ hàng điểm ảnh (i - 2)
    // Nhận dữ liệu đẩy ra từ Line Buffer 1
    line_buffer_ram #(
        .DATA_WIDTH(DATA_WIDTH),
        .DEPTH(IMG_WIDTH)
    ) lb0_inst (
        .clk  (clk),
        .ce   (in_valid),
        .addr (ptr),
        .din  (lb1_pixel),
        .dout (lb0_pixel)
    );

    // Luồng hàng hiện tại (i) được nối trực tiếp với đầu vào
    assign lb2_pixel = in_pixel;

    // Chèn thanh ghi căn chỉnh trễ tín hiệu Valid
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            out_valid <= 1'b0;
        end else begin
            out_valid <= in_valid;
        end
    end

endmodule

// Sub-module: RAM nội bộ cho từng dòng Line Buffer (RAM Dual-Port / FIFO RAM)
module line_buffer_ram #(
    parameter DATA_WIDTH = 4,
    parameter DEPTH      = 128
)(
    input  wire                  clk,
    input  wire                  ce,
    input  wire [$clog2(DEPTH)-1:0] addr,
    input  wire [DATA_WIDTH-1:0] din,
    output reg  [DATA_WIDTH-1:0] dout
);

    // Mảng lưu trữ dòng ảnh (Vivado tự động map vào Block RAM / SRL16)
    reg [DATA_WIDTH-1:0] mem [0:DEPTH-1];

    always @(posedge clk) begin
        if (ce) begin
            dout      <= mem[addr]; // Đọc dữ liệu cũ tại vị trí addr ra trước
            mem[addr] <= din;        // Ghi dữ liệu mới vào đúng vị trí addr
        end
    end

endmodule