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
