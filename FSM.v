module accelerator_fsm #(
    parameter IMG_WIDTH  = 128, // Kích thước ảnh 128x128
    parameter IMG_HEIGHT = 128
)(
    input  wire clk,
    input  wire reset,
    
    // Giao tiếp với MMIO_RegFile
    input  wire start_pulse,
    output reg  acc_busy,
    output reg  acc_done,
    
    // Giao tiếp điều khiển Bộ nhớ & Line Buffer
    output reg  line_buf_en,     // Kích hoạt ghi Line Buffer
    output reg  conv_valid_in,   // Cho phép Convolution Engine tính toán
    output reg [15:0] rd_addr,   // Địa chỉ đọc Image_RAM
    output reg [15:0] wr_addr    // Địa chỉ ghi Output_RAM
);

    // Định nghĩa các trạng thái FSM (One-hot hoặc Binary encoding)
    localparam S_IDLE    = 2'b00;
    localparam S_PREFILL = 2'b01;
    localparam S_COMPUTE = 2'b10;
    localparam S_DONE    = 2'b11;

    reg [1:0] current_state, next_state;

    // Các bộ đếm điểm ảnh
    reg [15:0] pixel_cnt;
    localparam PREFILL_LIMIT = IMG_WIDTH * 2;            // Nạp đủ 2 dòng
    localparam TOTAL_PIXELS  = IMG_WIDTH * IMG_HEIGHT;   // Tổng số pixel của ảnh

    // 1. Thanh ghi trạng thái (State Register)
    always @(posedge clk or posedge reset) begin
        if (reset)
            current_state <= S_IDLE;
        else
            current_state <= next_state;
    end

    // 2. Logic chuyển trạng thái (Next State Logic)
    always @(*) begin
        case (current_state)
            S_IDLE: begin
                if (start_pulse)
                    next_state = S_PREFILL;
                else
                    next_state = S_IDLE;
            end
            
            S_PREFILL: begin
                if (pixel_cnt == PREFILL_LIMIT - 1)
                    next_state = S_COMPUTE;
                else
                    next_state = S_PREFILL;
            end
            
            S_COMPUTE: begin
                if (pixel_cnt == TOTAL_PIXELS - 1)
                    next_state = S_DONE;
                else
                    next_state = S_COMPUTE;
            end
            
            S_DONE: begin
                next_state = S_IDLE;
            end
            
            default: next_state = S_IDLE;
        endcase
    end

    // 3. Quản lý bộ đếm pixel và địa chỉ đọc/ghi
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            pixel_cnt <= 16'd0;
            rd_addr   <= 16'd0;
            wr_addr   <= 16'd0;
        end else begin
            case (current_state)
                S_IDLE: begin
                    pixel_cnt <= 16'd0;
                    rd_addr   <= 16'd0;
                    wr_addr   <= 16'd0;
                end
                
                S_PREFILL: begin
                    pixel_cnt <= pixel_cnt + 1'b1;
                    rd_addr   <= rd_addr + 1'b1;
                end
                
                S_COMPUTE: begin
                    pixel_cnt <= pixel_cnt + 1'b1;
                    rd_addr   <= rd_addr + 1'b1;
                    wr_addr   <= wr_addr + 1'b1; // Bắt đầu ghi kết quả ra RAM
                end
                
                S_DONE: begin
                    pixel_cnt <= 16'd0;
                end
            endcase
        end
    end

    // 4. Logic tín hiệu đầu ra (Output Control Signals)
    always @(*) begin
        // Tín hiệu mặc định
        acc_busy      = 1'b1;
        acc_done      = 1'b0;
        line_buf_en   = 1'b0;
        conv_valid_in = 1'b0;

        case (current_state)
            S_IDLE: begin
                acc_busy = 1'b0;
            end
            
            S_PREFILL: begin
                line_buf_en = 1'b1; // Bật ghi Line Buffer
            end
            
            S_COMPUTE: begin
                line_buf_en   = 1'b1;
                conv_valid_in = 1'b1; // Cho phép đẩy ma trận 3x3 vào Convolution
            end
            
            S_DONE: begin
                acc_busy = 1'b0;
                acc_done = 1'b1; // Bật xung báo hoàn thành
            end
        endcase
    end

endmodule