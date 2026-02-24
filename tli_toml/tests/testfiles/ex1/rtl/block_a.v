module block_a (
    //ahb top 1 interface
    output         i_top1_hready,
    output [1:0]   i_top1_hresp,
    output [31:0]  i_top1_hrdata,
    input [1:0]  o_top1_htrans,
    input        o_top1_hwrite,
    input        o_top1_hmastlock,
    input [31:0] o_top1_haddr,
    input [2:0]  o_top1_hsize,
    input [2:0]  o_top1_hburst,
    input [3:0]  o_top1_hprot,
    input [31:0] o_top1_hwdata,
  

    // apb top 2 interface 
    input [31:0]              top2_apb_prdata,
    input                     top2_apb_pready,
    input                     top2_apb_pslverr,
    output  [3:0]             top2_apb_paddr,
    output  [3:0]             top2_apb_pstrb,
    output                    top2_apb_pwrite,
    output                    top2_apb_psel,
    output                    top2_apb_penable,
    output  [31:0]            top2_apb_pwdata,

    // apb top 3 interface
    input [31:0]              top3_apb_prdata,
    input                     top3_apb_pready,
    input                     top3_apb_pslverr,
    output  [9:0]             top3_apb_paddr,
    output  [3:0]             top3_apb_pstrb,
    output                    top3_apb_pwrite,
    output                    top3_apb_psel,
    output                    top3_apb_penable,
    output  [31:0]            top3_apb_pwdata,

    input en,
    input clk,
    input rstn
);

endmodule
