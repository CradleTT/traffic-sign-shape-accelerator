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
