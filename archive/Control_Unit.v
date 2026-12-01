module Control_Unit( input [6:0] instruction,
                     output reg Branch, MemRead, MemtoReg, MemWrite, ALUSrc, RegWrite, Jump, JALR,
                     output reg [1:0] ALUOp);
always@ (*)
    begin
        case(instruction)
        7'b0000000: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b00000000_00;
        7'b0110011: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b00100000_10; //R-type
        7'b0010011: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b10100000_10; //I-type
        7'b0000011: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b11110000_00; //L-type
        7'b0100011: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b10001000_00; //S-type
        7'b1100011: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b00000100_01; //B-type
        7'b1101111: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b10100010_00; //J-type
        7'b1100111: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b10100011_00; //J-type
        7'b0110111: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b10100000_11; //U-type
        7'b0010111: {ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, JALR, ALUOp} <= 10'b10100000_00; //U-type
        endcase
    end
endmodule
