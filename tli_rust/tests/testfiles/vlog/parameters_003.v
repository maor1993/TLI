module block_c #(
    parameter DATA_WIDTH = 32,
    parameter DATA_MULT = 3
) (
    output [2*(DATA_MULT*DATA_WIDTH):2]      top1_apb_prdata,

    input en,
    input clk,
    input rstn

);

endmodule
