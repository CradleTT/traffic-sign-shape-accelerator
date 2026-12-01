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
