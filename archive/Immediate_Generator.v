/*module ImmGen ( 
    input [6:0] Opcode,
    input [31:0] instruction,
    output reg [31:0] ImmExt
);
    always @(*) begin
        case (Opcode)
            7'b0000011: ImmExt = {{20{instruction[31]}}, instruction[31:20]}; // I-type (lw)
            7'b0010011: ImmExt = {{20{instruction[31]}}, instruction[31:20]}; // I-type (addi, ori...)
            7'b0100011: ImmExt = {{20{instruction[31]}}, instruction[31:25], instruction[11:7]}; // S-type (sw)
            7'b1100011: ImmExt = {{20{instruction[31]}}, instruction[7], instruction[30:25], instruction[11:8], 1'b0}; // B-type (beq)
            7'b0110111: ImmExt = {instruction[31:12], 12'b0}; // U-type (lui)
            7'b0010111: ImmExt = {instruction[31:12], 12'b0}; // U-type (auipc)
            default:    ImmExt = 32'h0;
        endcase
    end
endmodule */

`timescale 1ns / 1ps

module ImmGen ( 
    input [6:0] Opcode,
    input [31:0] instruction,
    output reg [31:0] ImmExt
);

    always @(*) begin
        case (Opcode)
            // I-type: Load (lw), Addi, Ori...
            7'b0000011,
            7'b0010011: ImmExt = {{20{instruction[31]}}, instruction[31:20]}; 

            // S-type: Store (sw) - Tải offset cho MMIO & RAM
            7'b0100011: ImmExt = {{20{instruction[31]}}, instruction[31:25], instruction[11:7]}; 

            // B-type: Branch (beq, bne...)
            7'b1100011: ImmExt = {{20{instruction[31]}}, instruction[7], instruction[30:25], instruction[11:8], 1'b0}; 

            // U-type: LUI, AUIPC (Dùng nạp Base Address MMIO 0x80000000)
            7'b0110111,
            7'b0010111: ImmExt = {instruction[31:12], 12'b0}; 

            // J-type: JAL (Nhảy vô điều kiện)
            7'b1101111: ImmExt = {{12{instruction[31]}}, instruction[19:12], instruction[20], instruction[30:21], 1'b0};

            default: ImmExt = 32'h00000000;
        endcase
    end

endmodule
