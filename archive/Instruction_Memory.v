/*module InstructionMemory( input [31:0] read_address,
                          output [31:0] instruction_out);                      
reg [31:0] I_Mem [0:63];
assign instruction_out = I_Mem[read_address[31:2]];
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
endmodule*/

`timescale 1ns / 1ps

module InstructionMemory( 
    input [31:0] read_address,
    output [31:0] instruction_out
);

    reg [31:0] I_Mem [0:63];

    // QUAN TRỌNG: Chia 4 bằng read_address[31:2] để trỏ đúng chỉ số mảng Word
    assign instruction_out = I_Mem[read_address[31:2]];

    initial begin
        I_Mem[0] = 32'h00000000; // PC = 0: nop
        
        // 1. Nạp Base Address MMIO (0x80000000) vào x10 -> lui x10, 0x80000
        I_Mem[4] = 32'h80000537; // PC = 4
        
        // 2. Nạp địa chỉ Nguồn SRC_ADDR (0x00000010 = 16) vào x11 -> addi x11, x0, 16
        I_Mem[8] = 32'h01000593; // PC = 8
        I_Mem[12] = 32'h00b52423; // PC = 12: sw x11, 8(x10)  -> Ghi SRC_ADDR (Offset 8)
        
        // 3. Nạp địa chỉ Đích DST_ADDR (0x00000020 = 32) vào x12 -> addi x12, x0, 32
        I_Mem[16] = 32'h02000613; // PC = 16
        I_Mem[20] = 32'h00c52623; // PC = 20: sw x12, 12(x10) -> Ghi DST_ADDR (Offset 12)
        
        // 4. BẬT XUNG START: Ghi x11 (bit 0 = 1) vào CTRL_REG (Offset 0) -> sw x11, 0(x10)
        I_Mem[24] = 32'h00b52023; // PC = 24: BẬT START_PULSE!
        
        // 5. Đọc cờ STAT_REG (Offset 4) -> lw x13, 4(x10)
        I_Mem[28] = 32'h00452683; // PC = 28
        
        I_Mem[32] = 32'h00000000; // PC = 32: nop
    end

endmodule
