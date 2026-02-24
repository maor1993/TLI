module block_c (
    output [1:0][3:0][15:0][31:0]      top1_apb_prdata,
    output                             top1_apb_pready,

    input  [15:0][4:0]             i_ddd_en,
    input                    i_ddd_trig,
    output                   o_output1,
    output                   o_output2,
    output                   o_output3,

    input en,
    input clk,
    input rstn

);

endmodule
