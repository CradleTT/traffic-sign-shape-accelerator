`timescale 1ns / 1ps

// TRAFFIC SIGN SHAPE RECOGNITION - HARDWARE ACCELERATOR TOP
// Stage 1 (stage1_top): status management (master FSM) + Image BRAM + edge pipeline
// Stage 2 (stage2_top, parallel shape recognition): integral projection unit va multiplierless extent unit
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

    wire                 edge_valid, edge_pixel, frame_end, acc_done;
    wire [X_WIDTH-1:0]   edge_x;
    wire [Y_WIDTH-1:0]   edge_y;

    stage1_top #(.DATA_WIDTH(DATA_WIDTH), .IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT), .INIT_FILE(INIT_FILE)) s1 (
        .clk(clk), .reset(reset), .edge_threshold(edge_threshold),
        .edge_valid(edge_valid), .edge_pixel(edge_pixel), .edge_x(edge_x), .edge_y(edge_y),
        .frame_end(frame_end), .acc_busy(acc_busy), .acc_done(acc_done));

    // Stage 2: parallel shape recognition (integral projection unit + multiplierless extent unit + hardware shape decision)
    stage2_top #(.IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT)) s2 (
        .clk(clk), .reset(reset),
        .edge_valid(edge_valid), .edge_pixel(edge_pixel), .edge_x(edge_x), .edge_y(edge_y), .frame_end(frame_end),
        .shape_class(shape_class), .class_valid(class_valid), .decision_done(decision_done));

endmodule
