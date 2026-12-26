module line_buffer_pool #(
    parameter DATA_WIDTH = 4,       // Độ rộng bit điểm ảnh (4-bit grayscale)
    parameter IMG_WIDTH  = 128      // Kích thước chiều rộng của ảnh (số pixel / hàng)
)(
    input  wire                  clk,
    input  wire                  rst,
    input  wire                  in_valid,  // Tín hiệu báo dữ liệu vào hợp lệ
    input  wire [DATA_WIDTH-1:0] in_pixel,  // Luồng điểm ảnh mới nhất từ bộ nhớ RAM
    
    output reg                   out_valid, // Tín hiệu báo 3 dòng đầu ra đồng bộ hợp lệ (trễ 2 clock so với in_valid)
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

    // PIPELINE CĂN CHỈNH 2 TẦNG (sửa lỗi lệch cột giữa 3 hàng)
    // Tầng A (in_valid): đọc/ghi lb1 tại ptr, chốt pixel hàng i và ptr.
    // Tầng B (valid_a) : đọc/ghi lb0 tại ptr_a bằng dữ liệu lb1 vừa đọc ra,
    //                    trễ thêm hàng i-1 và hàng i một nhịp.
    // Kết quả: lb0/lb1/lb2 cùng một cột, latency cố định = 2 clock.
    reg                          valid_a;
    reg [$clog2(IMG_WIDTH)-1:0]  ptr_a;     // Địa chỉ cột của pixel ở tầng A
    reg [DATA_WIDTH-1:0]         row2_a;    // Hàng i sau tầng A
    reg [DATA_WIDTH-1:0]         row2_b;    // Hàng i sau tầng B
    reg [DATA_WIDTH-1:0]         row1_b;    // Hàng i-1 sau tầng B
    wire [DATA_WIDTH-1:0]        lb1_dout;  // Hàng i-1 (đọc ra ở tầng A)

    always @(posedge clk or posedge rst) begin
        if (rst) begin
            valid_a   <= 1'b0;
            out_valid <= 1'b0;
            ptr_a     <= 0;
            row2_a    <= {DATA_WIDTH{1'b0}};
            row2_b    <= {DATA_WIDTH{1'b0}};
            row1_b    <= {DATA_WIDTH{1'b0}};
        end else begin
            valid_a   <= in_valid;
            out_valid <= valid_a;               // Valid trễ 2 nhịp, khớp với dữ liệu
            if (in_valid) begin
                ptr_a  <= ptr;
                row2_a <= in_pixel;
            end
            if (valid_a) begin
                row2_b <= row2_a;
                row1_b <= lb1_dout;
            end
        end
    end

    // Line Buffer 1: Lưu giữ hàng điểm ảnh (i - 1)
    // Nhận dữ liệu directly từ luồng in_pixel (tầng A)
    line_buffer_ram #(
        .DATA_WIDTH(DATA_WIDTH),
        .DEPTH(IMG_WIDTH)
    ) lb1_inst (
        .clk  (clk),
        .ce   (in_valid),
        .addr (ptr),
        .din  (in_pixel),
        .dout (lb1_dout)
    );

    // Line Buffer 0: Lưu giữ hàng điểm ảnh (i - 2)
    // Nhận dữ liệu đẩy ra từ Line Buffer 1, ghi đúng cột ptr_a (tầng B)
    line_buffer_ram #(
        .DATA_WIDTH(DATA_WIDTH),
        .DEPTH(IMG_WIDTH)
    ) lb0_inst (
        .clk  (clk),
        .ce   (valid_a),
        .addr (ptr_a),
        .din  (lb1_dout),
        .dout (lb0_pixel)
    );

    // Đầu ra 3 hàng đã căn thẳng cột
    assign lb1_pixel = row1_b;
    assign lb2_pixel = row2_b;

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