`timescale 1ns / 1ps

// IMAGE BRAM: bo nho anh 4-bit, nap bang $readmemh, doc dong bo 1 clock (Vivado infer Block RAM)
module image_bram #(
    parameter DATA_WIDTH = 4,
    parameter DEPTH      = 16384,          // IMG_WIDTH * IMG_HEIGHT
    parameter INIT_FILE  = "Test.hex",     // Moi dong 1 pixel hex, thu tu raster
    parameter ADDR_WIDTH = $clog2(DEPTH)
)(
    input                       clk,
    input                       rd_en,
    input      [ADDR_WIDTH-1:0] rd_addr,
    output reg [DATA_WIDTH-1:0] rd_data
);

    reg [DATA_WIDTH-1:0] mem [0:DEPTH-1];

    initial begin
        $readmemh(INIT_FILE, mem);
    end

    always @(posedge clk) begin
        if (rd_en)
            rd_data <= mem[rd_addr];
    end

endmodule
