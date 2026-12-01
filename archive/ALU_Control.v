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
