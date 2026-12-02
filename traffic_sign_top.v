`timescale 1ns / 1ps

// TRAFFIC SIGN SHAPE RECOGNITION - HARDWARE ACCELERATOR TOP
// Stage 1 (stage1_top): status management (master FSM) + Image BRAM + edge pipeline
// Stage 2 (parallel shape recognition): integral projection unit va multiplierless extent unit
//         cung nhan luong edge trong mot luot; hardware shape decision chay sau frame_end.
// shape_class[2:0]: 000 none, 001 tam giac, 010 tron, 011 vuong/chu nhat, 100 thoi, 101 bat giac, 111 uncertain.
module traffic_sign_top #(
    parameter DATA_WIDTH = 4,
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter INIT_FILE  = "Test.hex",
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT)
)(
    input                 clk,
    input                 reset,
    input  [DATA_WIDTH:0] edge_threshold,   // Nguong gradient (da duyet: 3)
    output [2:0]          shape_class,
    output                class_valid,      // Xung 1 nhip khi co ket qua
    output                decision_done,    // Giu 1 sau khi co ket qua
    output                acc_busy
);

    localparam CNT_WIDTH = 8;

    wire                 edge_valid, edge_pixel, frame_end, acc_done;
    wire [X_WIDTH-1:0]   edge_x;
    wire [Y_WIDTH-1:0]   edge_y;

    stage1_top #(.DATA_WIDTH(DATA_WIDTH), .IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT), .INIT_FILE(INIT_FILE)) s1 (
        .clk(clk), .reset(reset), .edge_threshold(edge_threshold),
        .edge_valid(edge_valid), .edge_pixel(edge_pixel), .edge_x(edge_x), .edge_y(edge_y),
        .frame_end(frame_end), .acc_busy(acc_busy), .acc_done(acc_done));

    // Cong doc mang dung chung
    wire [Y_WIDTH-1:0]   rd_row;
    wire [X_WIDTH-1:0]   rd_col;
    wire [CNT_WIDTH-1:0] max_ph, max_pv, ph_out, pv_out;
    wire [X_WIDTH-1:0]   rl_out, rr_out;
    wire                 has_out;

    integral_projection_unit #(.IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT), .CNT_WIDTH(CNT_WIDTH)) ipu (
        .clk(clk), .reset(reset), .in_valid(edge_valid), .in_edge(edge_pixel), .in_x(edge_x), .in_y(edge_y),
        .max_ph(max_ph), .max_pv(max_pv), .rd_row(rd_row), .ph_out(ph_out), .rd_col(rd_col), .pv_out(pv_out));

    wire [X_WIDTH-1:0] x_min, x_max;
    wire [Y_WIDTH-1:0] y_min, y_max;
    wire [14:0]        n_pixels;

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
