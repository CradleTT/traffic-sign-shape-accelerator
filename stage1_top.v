`timescale 1ns / 1ps

// STAGE 1 TOP: status management (master FSM) + Image BRAM + edge pipeline
// Tu chay sau reset, stream 1 pixel/clock, xuat luong edge_pixel (x, y) vung 124 x 124,
// phat frame_end sau pixel edge cuoi cung roi dung o DONE (acc_done = 1).
module stage1_top #(
    parameter DATA_WIDTH = 4,
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter INIT_FILE  = "Test.hex",
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT),
    parameter ADDR_WIDTH = $clog2(IMG_WIDTH * IMG_HEIGHT)
)(
    input                   clk,
    input                   reset,
    input  [DATA_WIDTH:0]   edge_threshold,   // Nguong gradient (giu co dinh)
    output                  edge_valid,
    output                  edge_pixel,
    output [X_WIDTH-1:0]    edge_x,
    output [Y_WIDTH-1:0]    edge_y,
    output                  frame_end,
    output                  acc_busy,
    output                  acc_done
);

    wire                  rd_en, pix_valid;
    wire [ADDR_WIDTH-1:0] rd_addr;
    wire [X_WIDTH-1:0]    x_cnt;
    wire [Y_WIDTH-1:0]    y_cnt;
    wire [DATA_WIDTH-1:0] pixel;

    // Pixel edge cuoi cung cua frame: (W-3, H-3)
    wire edge_last = edge_valid && (edge_x == IMG_WIDTH - 3) && (edge_y == IMG_HEIGHT - 3);

    accelerator_fsm #(.IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT)) fsm (
        .clk(clk), .reset(reset), .edge_last(edge_last),
        .acc_busy(acc_busy), .acc_done(acc_done), .frame_end(frame_end),
        .rd_en(rd_en), .rd_addr(rd_addr), .x_cnt(x_cnt), .y_cnt(y_cnt), .pix_valid(pix_valid));

    image_bram #(.DATA_WIDTH(DATA_WIDTH), .DEPTH(IMG_WIDTH * IMG_HEIGHT), .INIT_FILE(INIT_FILE)) bram (
        .clk(clk), .rd_en(rd_en), .rd_addr(rd_addr), .rd_data(pixel));

    stage1_edge_pipeline #(.DATA_WIDTH(DATA_WIDTH), .IMG_WIDTH(IMG_WIDTH), .IMG_HEIGHT(IMG_HEIGHT)) edges (
        .clk(clk), .reset(reset), .in_valid(pix_valid), .in_pixel(pixel),
        .edge_threshold(edge_threshold),
        .edge_valid(edge_valid), .edge_pixel(edge_pixel), .edge_x(edge_x), .edge_y(edge_y));

endmodule
