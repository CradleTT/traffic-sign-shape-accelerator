`timescale 1ns / 1ps

// STAGE 2 TOP: parallel shape recognition
// Nhan luong edge (edge_valid, edge_pixel, edge_x, edge_y) va frame_end tu stage1_top.
//   integral projection unit va multiplierless extent unit cung nhan luong edge trong mot luot (song song);
//   hardware shape decision chay sau frame_end, doc mang cua hai khoi qua cong rd_row / rd_col dung chung.
// shape_class[2:0]: 000 none, 001 tam giac, 010 tron, 011 vuong/chu nhat, 100 thoi, 101 bat giac, 111 uncertain.
// Chi dung bo cong, bo so sanh va shift (0 DSP).
module stage2_top #(
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT)
)(
    input                clk,
    input                reset,
    input                edge_valid,
    input                edge_pixel,
    input  [X_WIDTH-1:0] edge_x,
    input  [Y_WIDTH-1:0] edge_y,
    input                frame_end,        // Xung tu master FSM, bat dau hardware shape decision
    output [2:0]         shape_class,
    output               class_valid,      // Xung 1 nhip khi co ket qua
    output               decision_done     // Giu 1 sau khi co ket qua
);
    localparam CNT_WIDTH = 8;

    // Cong doc mang dung chung
    wire [Y_WIDTH-1:0]   rd_row;
    wire [X_WIDTH-1:0]   rd_col;
    wire [CNT_WIDTH-1:0] max_ph, max_pv, ph_out, pv_out;
    wire [X_WIDTH-1:0]   rl_out, rr_out;
    wire                 has_out;

    integral_projection_unit #(.IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT), .CNT_WIDTH(CNT_WIDTH)) ipu (
        .clk(clk), .reset(reset), .in_valid(edge_valid), .in_edge(edge_pixel), .in_x(edge_x), .in_y(edge_y),
        .max_ph(max_ph), .max_pv(max_pv), .rd_row(rd_row), .ph_out(ph_out), .rd_col(rd_col), .pv_out(pv_out));

    // Khung bao toan cuc va N_pixels chua dung trong cay quyet dinh (giu de debug, synthesis se loai bo)
    wire [X_WIDTH-1:0] x_min, x_max;
    wire [Y_WIDTH-1:0] y_min, y_max;
    wire [$clog2(IMG_WIDTH * IMG_HEIGHT + 1)-1:0] n_pixels;

    multiplierless_extent_unit #(.IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT)) meu (
        .clk(clk), .reset(reset), .in_valid(edge_valid), .in_edge(edge_pixel), .in_x(edge_x), .in_y(edge_y),
        .x_min(x_min), .x_max(x_max), .y_min(y_min), .y_max(y_max), .n_pixels(n_pixels),
        .rd_row(rd_row), .rl_out(rl_out), .rr_out(rr_out), .has_out(has_out));

    hardware_shape_decision #(.IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT), .CNT_WIDTH(CNT_WIDTH)) hsd (
        .clk(clk), .reset(reset), .start(frame_end),
        .max_ph(max_ph), .max_pv(max_pv), .ph_out(ph_out), .pv_out(pv_out), .rd_col(rd_col), .rd_row(rd_row),
        .rl_out(rl_out), .rr_out(rr_out), .has_out(has_out),
        .shape_class(shape_class), .class_valid(class_valid), .decision_done(decision_done));

endmodule
