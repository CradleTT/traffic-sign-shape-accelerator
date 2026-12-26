`timescale 1ns / 1ps

// STATUS MANAGEMENT (MASTER FSM) va bo dem toa do (x, y)
// - Tu chay sau khi reset ha xuong (khong co start_pulse / MMIO), xu ly dung 1 frame roi dung o DONE.
// - Sinh dia chi doc Image BRAM (dem tang, khong dung phep nhan) va bo dem toa do (x, y) cua pixel dang doc.
// - BRAM doc dong bo 1 clock: pix_valid = rd_en tre 1 clock, khop voi du lieu ra cua BRAM.
// - frame_end: xung 1 clock sau khi pixel edge cuoi cung ra khoi pipeline (edge_last).
//
// Trang thai: IDLE -> PREFILL (2 dong dau) -> COMPUTE (phan con lai) -> FLUSH (cho pipeline rong) -> DONE
module accelerator_fsm #(
    parameter IMG_WIDTH  = 128, // Kích thước ảnh 128x128
    parameter IMG_HEIGHT = 128,
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT),
    parameter ADDR_WIDTH = $clog2(IMG_WIDTH * IMG_HEIGHT)   // Hang so luc elaboration, khong phai datapath
)(
    input  wire clk,
    input  wire reset,

    // Phan hoi tu pipeline: pixel edge cuoi cung cua frame dang ra
    input  wire edge_last,

    // Trang thai
    output reg  acc_busy,
    output reg  acc_done,
    output reg  frame_end,

    // Giao tiep Image BRAM va pipeline
    output reg                   rd_en,     // Doc BRAM o nhip nay
    output reg  [ADDR_WIDTH-1:0] rd_addr,   // Địa chỉ đọc Image_RAM
    output reg  [X_WIDTH-1:0]    x_cnt,     // Toa do x cua pixel dang doc
    output reg  [Y_WIDTH-1:0]    y_cnt,     // Toa do y cua pixel dang doc
    output reg                   pix_valid  // Du lieu BRAM hop le (rd_en tre 1 clock)
);

    // Định nghĩa các trạng thái FSM
    localparam S_IDLE    = 3'd0;
    localparam S_PREFILL = 3'd1;
    localparam S_COMPUTE = 3'd2;
    localparam S_FLUSH   = 3'd3;
    localparam S_DONE    = 3'd4;

    reg [2:0] current_state, next_state;

    wire last_col   = (x_cnt == IMG_WIDTH - 1);
    wire last_pixel = last_col && (y_cnt == IMG_HEIGHT - 1);
    wire prefill_end = last_col && (y_cnt == 1);   // Het 2 dong dau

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
            S_IDLE:    next_state = S_PREFILL;                          // Tu chay sau reset
            S_PREFILL: next_state = prefill_end ? S_COMPUTE : S_PREFILL;
            S_COMPUTE: next_state = last_pixel  ? S_FLUSH   : S_COMPUTE;
            S_FLUSH:   next_state = edge_last   ? S_DONE    : S_FLUSH;
            S_DONE:    next_state = S_DONE;                             // Dung lai den khi reset
            default:   next_state = S_IDLE;
        endcase
    end

    // 3. Bo dem toa do (x, y) va dia chi doc
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            x_cnt   <= 0;
            y_cnt   <= 0;
            rd_addr <= 0;
        end else if (current_state == S_PREFILL || current_state == S_COMPUTE) begin
            rd_addr <= rd_addr + 1'b1;
            if (last_col) begin
                x_cnt <= 0;
                y_cnt <= y_cnt + 1'b1;
            end else begin
                x_cnt <= x_cnt + 1'b1;
            end
        end
    end

    // 4. Tín hiệu điều khiển (registered)
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            pix_valid <= 1'b0;
            frame_end <= 1'b0;
        end else begin
            pix_valid <= rd_en;                                          // Khop latency doc BRAM
            frame_end <= (current_state == S_FLUSH) && edge_last;        // Xung 1 clock
        end
    end

    always @(*) begin
        rd_en    = (current_state == S_PREFILL) || (current_state == S_COMPUTE);
        acc_busy = (current_state != S_IDLE) && (current_state != S_DONE);
        acc_done = (current_state == S_DONE);
    end

endmodule
