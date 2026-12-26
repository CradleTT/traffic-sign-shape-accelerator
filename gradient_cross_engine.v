`timescale 1ns / 1ps

// GRADIENT CROSS ENGINE (tang 2 cua Stage 1) + bo so sanh threshold
//     d = |p12 - p10| + |p21 - p01|         (gradient xap xi chuan L1, 0..30)
//     edge_pixel = (d >= edge_threshold)    (1-bit)
// Chi dung so sanh, tru va cong (0 DSP). edge_threshold la cong vao cau hinh duoc,
// phai giu on dinh trong suot mot frame.
// Latency: 2 clock (tang 1: 2 tri tuyet doi, tang 2: cong + so sanh). valid, x, y di kem.
module gradient_cross_engine #(
    parameter DATA_WIDTH = 4,
    parameter X_WIDTH    = 7,
    parameter Y_WIDTH    = 7
)(
    input                       clk,
    input                       reset,
    input                       in_valid,
    input      [X_WIDTH-1:0]    in_x,
    input      [Y_WIDTH-1:0]    in_y,
    input      [DATA_WIDTH-1:0] p01,             // Tren
    input      [DATA_WIDTH-1:0] p10,             // Trai
    input      [DATA_WIDTH-1:0] p12,             // Phai
    input      [DATA_WIDTH-1:0] p21,             // Duoi
    input      [DATA_WIDTH:0]   edge_threshold,  // Nguong (0..31)
    output reg                  out_valid,
    output reg [X_WIDTH-1:0]    out_x,
    output reg [Y_WIDTH-1:0]    out_y,
    output reg [DATA_WIDTH:0]   grad_mag,        // d (de debug / kiem tra)
    output reg                  edge_pixel
);

    // TANG 1: TRI TUYET DOI BANG SO SANH + TRU (khong can so co dau)
    reg [DATA_WIDTH-1:0] abs_h, abs_v;
    reg                  v1;
    reg [X_WIDTH-1:0]    x1;
    reg [Y_WIDTH-1:0]    y1;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            abs_h <= 0;
            abs_v <= 0;
            v1    <= 1'b0;
            x1    <= 0;
            y1    <= 0;
        end else begin
            v1 <= in_valid;
            if (in_valid) begin
                abs_h <= (p12 >= p10) ? (p12 - p10) : (p10 - p12);
                abs_v <= (p21 >= p01) ? (p21 - p01) : (p01 - p21);
                x1    <= in_x;
                y1    <= in_y;
            end
        end
    end

    // TANG 2: CONG VA SO SANH NGUONG
    wire [DATA_WIDTH:0] grad = abs_h + abs_v;

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            out_valid  <= 1'b0;
            out_x      <= 0;
            out_y      <= 0;
            grad_mag   <= 0;
            edge_pixel <= 1'b0;
        end else begin
            out_valid <= v1;
            if (v1) begin
                grad_mag   <= grad;
                edge_pixel <= (grad >= edge_threshold);
                out_x      <= x1;
                out_y      <= y1;
            end
        end
    end

endmodule
