`timescale 1ns / 1ps

// STAGE 1 EDGE PIPELINE: anh 4-bit -> Gaussian cross -> Gradient cross -> threshold -> edge_pixel
//
//   in_pixel --> LBuffer_WinGen #1 (W) --> Convolution_Engine (Gaussian) --g-->
//            --> LBuffer_WinGen #2 (W-2) --> gradient_cross_engine --> edge_pixel, edge_valid, edge_x, edge_y
//
// Bo dem toa do (x, y) dat sau moi window generator, dem theo win_valid (chiu duoc khoang trong valid).
// Chi xuat cua so day du ben trong anh (khong padding):
//   - Gaussian hop le tai x, y = 1 .. W-2   (126 x 126)
//   - Edge hop le tai     x, y = 2 .. W-3   (124 x 124)
// edge_x, edge_y la toa do trong anh goc.
// Latency tung tang: LBuffer_WinGen 3 clock, Convolution_Engine 2 clock, gradient_cross_engine 2 clock
// (cong them do tre dong cua line buffer: dau ra cua so tre 1 dong + 1 cot so voi tam).
module stage1_edge_pipeline #(
    parameter DATA_WIDTH = 4,
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT)
)(
    input                     clk,
    input                     reset,
    input                     in_valid,
    input  [DATA_WIDTH-1:0]   in_pixel,
    input  [DATA_WIDTH:0]     edge_threshold,   // Nguong gradient (giu co dinh trong frame)
    output                    edge_valid,
    output                    edge_pixel,
    output [X_WIDTH-1:0]      edge_x,
    output [Y_WIDTH-1:0]      edge_y
);

    localparam G_WIDTH = IMG_WIDTH - 2;    // Do rong anh sau Gaussian
    localparam G_HEIGHT = IMG_HEIGHT - 2;

    // ---------------- TANG GAUSSIAN ----------------
    wire [DATA_WIDTH-1:0] a00, a01, a02, a10, a11, a12, a20, a21, a22;
    wire                  a_valid;

    LBuffer_WinGen #(.DATA_WIDTH(DATA_WIDTH), .IMG_WIDTH(IMG_WIDTH)) win_gauss (
        .clk(clk), .reset(reset), .in_valid(in_valid), .in_pixel(in_pixel),
        .p00(a00), .p01(a01), .p02(a02),
        .p10(a10), .p11(a11), .p12(a12),
        .p20(a20), .p21(a21), .p22(a22),
        .win_valid(a_valid));

    // Bo dem toa do (x, y) cua pixel moi nhat da vao cua so #1
    reg [X_WIDTH-1:0] ax;
    reg [Y_WIDTH-1:0] ay;
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            ax <= 0;
            ay <= 0;
        end else if (a_valid) begin
            if (ax == IMG_WIDTH - 1) begin
                ax <= 0;
                ay <= (ay == IMG_HEIGHT - 1) ? {Y_WIDTH{1'b0}} : ay + 1'b1;
            end else begin
                ax <= ax + 1'b1;
            end
        end
    end

    // Cua so day du khi pixel moi nhat co x >= 2, y >= 2; tam = (x-1, y-1)
    wire a_full = a_valid && (ax >= 2) && (ay >= 2);

    wire                  g_valid;
    wire [X_WIDTH-1:0]    g_x;
    wire [Y_WIDTH-1:0]    g_y;
    wire [DATA_WIDTH-1:0] g_pixel;

    Convolution_Engine #(.DATA_WIDTH(DATA_WIDTH), .X_WIDTH(X_WIDTH), .Y_WIDTH(Y_WIDTH)) gauss (
        .clk(clk), .reset(reset),
        .in_valid(a_full), .in_x(ax - 1'b1), .in_y(ay - 1'b1),
        .p01(a01), .p10(a10), .p11(a11), .p12(a12), .p21(a21),
        .out_valid(g_valid), .out_x(g_x), .out_y(g_y), .out_pixel(g_pixel));

    // ---------------- TANG GRADIENT ----------------
    // Luong Gaussian chi gom vung 126 x 126 nen line buffer #2 co do rong W-2
    wire [DATA_WIDTH-1:0] b00, b01, b02, b10, b11, b12, b20, b21, b22;
    wire                  b_valid;

    LBuffer_WinGen #(.DATA_WIDTH(DATA_WIDTH), .IMG_WIDTH(G_WIDTH)) win_grad (
        .clk(clk), .reset(reset), .in_valid(g_valid), .in_pixel(g_pixel),
        .p00(b00), .p01(b01), .p02(b02),
        .p10(b10), .p11(b11), .p12(b12),
        .p20(b20), .p21(b21), .p22(b22),
        .win_valid(b_valid));

    // Bo dem toa do trong anh Gaussian (0 .. W-3)
    reg [X_WIDTH-1:0] bx;
    reg [Y_WIDTH-1:0] by;
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            bx <= 0;
            by <= 0;
        end else if (b_valid) begin
            if (bx == G_WIDTH - 1) begin
                bx <= 0;
                by <= (by == G_HEIGHT - 1) ? {Y_WIDTH{1'b0}} : by + 1'b1;
            end else begin
                bx <= bx + 1'b1;
            end
        end
    end

    // Tam trong anh Gaussian = (bx-1, by-1) -> trong anh goc = (bx, by)
    wire b_full = b_valid && (bx >= 2) && (by >= 2);

    wire [DATA_WIDTH:0] grad_mag;   // Giu lai de debug / testbench

    gradient_cross_engine #(.DATA_WIDTH(DATA_WIDTH), .X_WIDTH(X_WIDTH), .Y_WIDTH(Y_WIDTH)) grad (
        .clk(clk), .reset(reset),
        .in_valid(b_full), .in_x(bx), .in_y(by),
        .p01(b01), .p10(b10), .p12(b12), .p21(b21),
        .edge_threshold(edge_threshold),
        .out_valid(edge_valid), .out_x(edge_x), .out_y(edge_y),
        .grad_mag(grad_mag), .edge_pixel(edge_pixel));

endmodule
