module ALU_unit ( input [31:0] A, B,
                  input [3:0] Control_in,
                  output reg zero,
                  output reg [31:0] ALU_result );
always @(Control_in, A, B)
begin
        case(Control_in)
        4'b0000: begin if (A + B == 0) zero <= 1; else zero <= 0; ALU_result <= A + B; end
        4'b0001: begin if (A - B == 0) zero <= 1; else zero <= 0; ALU_result <= A - B; end
        4'b0010: begin if (A & B == 0) zero <= 1; else zero <= 0; ALU_result <= A & B; end
        4'b0011: begin if (A | B == 0) zero <= 1; else zero <= 0; ALU_result <= A | B; end
        4'b0100: begin if (A ^ B == 0) zero <= 1; else zero <= 0; ALU_result <= A ^ B; end
        4'b0101: begin if ((A << B[4:0]) == 0) zero <= 1; else zero <= 0; ALU_result <= A << B[4:0]; end
        4'b0110: begin if ((A >> B[4:0]) == 0) zero <= 1; else zero <= 0; ALU_result <= A >> B[4:0]; end
        4'b0111: begin if ((A >>> B[4:0]) == 0) zero <= 1; else zero <= 0; ALU_result <= A >>> B[4:0]; end
        4'b1000: begin ALU_result <= ($signed(A) < $signed(B)) ? 1 : 0; end
        4'b1001: begin ALU_result <= A < B ? 1 : 0; end
        4'b1010: begin if (B == 0) zero <= 1; else zero <= 0; ALU_result <= B; end  
        default: ALU_result = 0;
        endcase
end
endmodule

module Adder ( input [31:0] in1, in2,
               output [31:0] sum);
assign sum = in1 + in2;
endmodule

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

module Risc_V (input clk, reset);
wire [31:0] PcTarget, PcOut, nextPCOut, InstructionsOut, readdata1, readdata2, Result, ImmExtOut, Mux1Out, ALUresultOut, sumOut, DataMemoryOut;
wire [1:0] ALUOpOut, PCSourceOut;
wire [3:0] ALUControlOut;
wire BranchOut, MemReadOut, MemtoRegOut, MemWriteOut, ALUSrcOut, RegWriteOut, JumpOut, JALROut, Zer0;
Program_Counter Program_Counter( .clk(clk), .reset(reset), .PC_in(PcTarget), .PC_out(PcOut));
InstructionMemory InstructionMemory( .read_address(PcOut), .instruction_out(InstructionsOut));
PcPlus4 PcPlus4( .fromPC(PcOut), .nextPC(nextPCOut));
Control_Unit Control_Unit( .instruction(InstructionsOut[6:0]), .Branch(BranchOut), .MemRead(MemReadOut), .MemtoReg(MemtoRegOut), .MemWrite(MemWriteOut), .ALUSrc(ALUSrcOut), .RegWrite(RegWriteOut), .Jump(JumpOut), .JALR(JALROut), .ALUOp(ALUOpOut));
Register_File Register_File( .clk(clk) , .WriteReg(RegWriteOut), .Rs1(InstructionsOut[19:15]), .Rs2(InstructionsOut[24:20]), .Rd(InstructionsOut[11:7]), .Write_data(Result), .read_data1(readdata1), .read_data2(readdata2));
ImmGen ImmGen( .Opcode(InstructionsOut[6:0]), .instruction(InstructionsOut), .ImmExt(ImmExtOut));
Mux1 Mux1( .sellect(ALUSrcOut), .I11(readdata2), .I12(ImmExtOut), .Y1(Mux1Out));
ALU_Control ALU_Control( .fun7(InstructionsOut[31:25]), .fun3(InstructionsOut[14:12]), .ALUop(ALUOpOut), .Control_out(ALUControlOut));
ALU_unit ALU_unit( .A(readdata1), .B(Mux1Out), .Control_in(ALUControlOut), .zero(Zer0), .ALU_result(ALUresultOut));
Adder Adder(.in1(PcOut), .in2(ImmExtOut), .sum(sumOut));
PC_Source PC_Source( .branch(BranchOut), .zero(Zer0), .Jump(JumpOut), .JALR(JALROut), .PCSource_out(PCSourceOut));
Mux2 Mux2( .sellect(PCSourceOut), .I21(nextPCOut), .I22(sumOut), .I23(ALUresultOut), .Y2(PcTarget));
Data_memory Data_memory( .clk(clk), .reset(reset), .MemWrite(MemWriteOut), .MemRead(MemReadOut), .read_address(ALUresultOut), .Write_data(readdata2), .MemoryData_out(DataMemoryOut));
Mux3 Mux3( .sellect(MemtoRegOut), .I31(ALUresultOut), .I32(DataMemoryOut), .Y3(Result));
endmodule

module PcPlus4( input [31:0] fromPC,
                output [31:0] nextPC);
    assign nextPC = 4 + fromPC; 
endmodule

module Program_Counter ( input clk, reset,
                        input      [31:0] PC_in,
                        output reg [31:0] PC_out);          
           always @(posedge clk or posedge reset)
           begin
            if (reset)
              PC_out <= 32'b00;
            else
              PC_out <= PC_in;
           end             
endmodule

module Data_memory ( input clk, reset, MemWrite, MemRead,
                     input [31:0] read_address, Write_data,
                     output [31:0] MemoryData_out);
integer i;
reg [31:0] D_mem [31:0];
always @(posedge clk or posedge reset)
begin
if (reset)
            begin
                    for(i=0; i<32; i=i+1) begin
                    D_mem[i] <= 32'b00; end
            end
else if (MemWrite) begin
            D_mem[read_address] <= Write_data;
            end
end
assign MemoryData_out = (MemRead) ? D_mem[read_address] : 32'b00;
endmodule

module ALU_Control( input [6:0] fun7,
                    input [2:0] fun3,
                    input [1:0] ALUop,
                    output reg [3:0] Control_out);    
always @(*)
begin
        case(ALUop)
         2'b00: Control_out = 4'b0000;   //ADD (Load/Store)         
         2'b01: Control_out = 4'b0001;   //SUB (Branch)         
         2'b10: begin
            case({fun7, fun3})
              10'b0000000_000: Control_out <= 4'b0000; //ADD (R/I-type ADD/ADDI)
              10'b0100000_000: Control_out <= 4'b0001; //SUB (R-type SUB)
              10'b0000000_111: Control_out <= 4'b0010; //AND
              10'b0000000_110: Control_out <= 4'b0011; //OR
              10'b0000000_100: Control_out <= 4'b0100; //XOR
              10'b0000000_001: Control_out <= 4'b0101; //SLL
              10'b0000000_101: Control_out <= 4'b0110; //SRL
              10'b0100000_101: Control_out <= 4'b0111; //SRA
              10'b0000000_010: Control_out <= 4'b1000; //SLT
              10'b0000000_011: Control_out <= 4'b1001; //SLTU
            endcase
        end
        2'b11: Control_out = 4'b1010; //LUI         
endcase
end                    
endmodule

module PC_Source ( input branch, zero, Jump, JALR,
                   output reg [1:0] PCSource_out);
always @(*) begin
    if (Jump && JALR)
        PCSource_out = 2'b10;        // JAL
    else if (Jump)
        PCSource_out = 2'b01;        // JALR
    else if (branch && zero)
        PCSource_out = 2'b01;        // BEQ taken
    else
        PCSource_out = 2'b00;        // PC + 4
end
endmodule

module ImmGen ( input [6:0] Opcode,
                input [31:0] instruction,
                output reg [31:0] ImmExt);
always@ (*)
begin
case (Opcode)
7'b0010011 : ImmExt = {{20{instruction [31]}}, instruction [31:20]}; // I-type (ALU) – ADDI, ANDI, ORI
7'b0000011 : ImmExt = {{20{instruction [31]}}, instruction [31:20]}; // Load – LB, LH, LW
7'b0100011 : ImmExt = {{20{instruction [31]}}, instruction [31:25], instruction [11:7]}; //Store – SB, SH, SW
7'b1100011 : ImmExt = {{19{instruction [31]}}, instruction [31], instruction [7], instruction [30:25], instruction [11:8], 1'b0}; // Branch – BEQ, BNE, BLT
7'b0110111 : ImmExt = {instruction [31:12], 12'b0}; //LUI
7'b0010111 : ImmExt = {instruction [31:12], 12'b0};  //AUIPC
endcase
end
endmodule

module Mux1 ( input sellect,                        //For Imm
              input [31:0] I11, I12,
              output [31:0] Y1);
         assign Y1 = (sellect == 0) ? I11 : I12;             
endmodule

module Mux2 ( input [1:0] sellect,              //For Branch and Jump
              input [31:0] I21, I22, I23,
              output reg [31:0] Y2);   
always@ (*)
begin
case (sellect)
    2'b00: Y2 = I21;
    2'b01: Y2 = I22;
    2'b10: Y2 = I23;
endcase
end     
endmodule

module Mux3 ( input sellect,                        //For Data memory
              input [31:0] I31, I32,
              output [31:0] Y3);     
         assign Y3 = (sellect == 0) ? I31 : I32;         
endmodule

module InstructionMemory( input [31:0] read_address,
                          output [31:0] instruction_out);                      
reg [31:0] I_Mem [46:0];
assign instruction_out = I_Mem[read_address];
initial begin
I_Mem[0] = 32'b00;
I_Mem[4] = 32'b0000000_11001_10000_000_01101_0110011; //add x13 x16 x25
I_Mem[8] = 32'b0100000_00011_01000_000_00101_0110011; //sub x5 x8 x3
I_Mem[12] = 32'b0000000_00011_00010_111_00001_0110011; // and x6, x1, x25
I_Mem[16] = 32'b0000000_00101_00011_110_00100_0110011; // or x4, x5, x25
I_Mem[20] = 32'b000000000011_10101_000_10110_0010011; // addi x22, x21, 3
I_Mem[24] = 32'b000000000001_01000_110_01001_0010011; // ori x9, x10, 3
I_Mem[28] = 32'b000000001111_00101_010_01000_0000011; // lw x8, 15(x5)
I_Mem[32] = 32'b000000000011_00011_010_01001_0000011; // lw x9, 3(x5)
I_Mem[36] = 32'b0000000_01111_00101_010_01100_0100011; // sw x15, 12(x5)
I_Mem[40] = 32'b0000000_01110_00110_010_01010_0100011; // sw x14, 10(x6)
I_Mem[44] = 32'h00948663; // beq x9,x9,12
end
endmodule

module Register_File( input clk, WriteReg,
                 input [4:0] Rs1, Rs2, Rd,
                 input [31:0] Write_data,
                 output [31:0] read_data1, read_data2);
reg [31:0] Registers [31:0];
initial begin
Registers [0] = 0;
Registers [1] = 1;
Registers [2] = 2;
Registers [3] = 3;
Registers [4] = 4;
Registers [5] = 5;
Registers [6] = 6;
Registers [7] = 7;
Registers [8] = 8;
Registers [9] = 9;
Registers [10] = 10;
Registers [11] = 11;
Registers [12] = 12;
Registers [13] = 13;
Registers [14] = 14;
Registers [15] = 15;
Registers [16] = 16;
Registers [17] = 17;
Registers [18] = 18;
Registers [19] = 19;
Registers [20] = 20;
Registers [21] = 21;
Registers [22] = 22;
Registers [23] = 23;
Registers [24] = 24;
Registers [25] = 25;
Registers [26] = 26;
Registers [27] = 27;
Registers [28] = 28;
Registers [29] = 29;
Registers [30] = 30;
Registers [31] = 31;
end
always@ (posedge clk)
begin
if(WriteReg)
    begin
    Registers [Rd] <= Write_data;
    end
end
assign read_data1 = Registers[Rs1];
assign read_data2 = Registers[Rs2];
endmodule


