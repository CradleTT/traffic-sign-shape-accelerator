`timescale 1ns / 1ps

// MULTIPLIERLESS EXTENT UNIT (Stage 2, chay song song voi integral projection unit tren cung luong edge)
//   Xmin, Xmax, Ymin, Ymax, N_pixels : khung bao toan cuc va so pixel edge (bo so sanh + bo dem)
//   RL[y], RR[y], HAS[y]             : mep trai / phai cua dong y va co dong co edge (ghi khi het dong)
// hardware_shape_decision doc RL/RR/HAS qua cong rd_row sau frame_end de do do rong dong.
// Chi dung bo so sanh va bo dem (0 DSP).
module multiplierless_extent_unit #(
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT),
    parameter N_WIDTH    = $clog2(IMG_WIDTH * IMG_HEIGHT + 1),   // Hang so luc elaboration
    parameter X_LAST     = IMG_WIDTH - 3
)(
    input                      clk,
    input                      reset,
    input                      in_valid,
    input                      in_edge,
    input      [X_WIDTH-1:0]   in_x,
    input      [Y_WIDTH-1:0]   in_y,
    output reg [X_WIDTH-1:0]   x_min,
    output reg [X_WIDTH-1:0]   x_max,
    output reg [Y_WIDTH-1:0]   y_min,
    output reg [Y_WIDTH-1:0]   y_max,
    output reg [N_WIDTH-1:0]   n_pixels,
    input      [Y_WIDTH-1:0]   rd_row,
    output     [X_WIDTH-1:0]   rl_out,
    output     [X_WIDTH-1:0]   rr_out,
    output                     has_out
);

    reg [X_WIDTH-1:0] rl  [0:IMG_HEIGHT-1];
    reg [X_WIDTH-1:0] rr  [0:IMG_HEIGHT-1];
    reg               has [0:IMG_HEIGHT-1];

    reg               row_has;    // Dong hien tai da co edge
    reg [X_WIDTH-1:0] row_l;      // Edge dau tien trong dong
    reg [X_WIDTH-1:0] row_r;      // Edge cuoi cung trong dong

    integer i;
    initial begin
        for (i = 0; i < IMG_HEIGHT; i = i + 1) begin rl[i] = 0; rr[i] = 0; has[i] = 1'b0; end
    end

    // Gia tri cua dong tinh ca pixel hien tai
    wire               cur_has = row_has | in_edge;
    wire [X_WIDTH-1:0] cur_l   = row_has ? row_l : in_x;
    wire [X_WIDTH-1:0] cur_r   = in_edge ? in_x : row_r;

    // Ghi mang khi het dong (LUTRAM, khong reset)
    always @(posedge clk) begin
        if (in_valid && in_x == X_LAST) begin
            rl[in_y]  <= cur_l;
            rr[in_y]  <= cur_r;
            has[in_y] <= cur_has;
        end
    end

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            row_has  <= 1'b0;
            row_l    <= 0;
            row_r    <= 0;
            x_min    <= {X_WIDTH{1'b1}};
            x_max    <= 0;
            y_min    <= {Y_WIDTH{1'b1}};
            y_max    <= 0;
            n_pixels <= 0;
        end else if (in_valid) begin
            if (in_x == X_LAST) begin
                row_has <= 1'b0;
            end else begin
                row_has <= cur_has;
                row_l   <= cur_l;
                row_r   <= cur_r;
            end
            if (in_edge) begin
                n_pixels <= n_pixels + 1'b1;
                if (in_x < x_min) x_min <= in_x;
                if (in_x > x_max) x_max <= in_x;
                if (in_y < y_min) y_min <= in_y;
                if (in_y > y_max) y_max <= in_y;
            end
        end
    end

    assign rl_out  = rl[rd_row];
    assign rr_out  = rr[rd_row];
    assign has_out = has[rd_row];

endmodule
