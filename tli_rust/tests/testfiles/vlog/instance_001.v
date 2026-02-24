module tb ();





block_c  block_c1_inst (
    .top1_apb_prdata(top1_apb_prdata),
    .top1_apb_pready(top1_apb_pready),
    .top1_apb_slverr(top1_apb_slverr),
    .top1_apb_paddr(top1_apb_paddr),
    .top1_apb_pstrb(top1_apb_pstrb),
    .top1_apb_pwrite(top1_apb_pwrite),
    .top1_apb_psel(top1_apb_psel),
    .top1_apb_penable(top1_apb_penable),
    .top1_apb_pwdata(top1_apb_pwdata),
    .i_dd_en(i_dd_en),
    .i_dd_trig(i_dd_trig),
    .o_output1(o_output1),
    .o_output2(o_output2),
    .o_output3(o_output3),
    .en(en),
    .clk(clk),
    .rstn(rstn)
  );

block_c  block_c2_inst (
    .top1_apb_prdata(top1_apb_prdata),
    .top1_apb_pready(top1_apb_pready),
    .top1_apb_slverr(top1_apb_slverr),
    .top1_apb_paddr(top1_apb_paddr),
    .top1_apb_pstrb(top1_apb_pstrb),
    .top1_apb_pwrite(top1_apb_pwrite),
    .top1_apb_psel(top1_apb_psel),
    .top1_apb_penable(top1_apb_penable),
    .top1_apb_pwdata(top1_apb_pwdata),
    .i_dd_en(i_dd_en),
    .i_dd_trig(i_dd_trig),
    .o_output1(o_output1),
    .o_output2(o_output2),
    .o_output3(o_output3),
    .en(en),
    .clk(clk),
    .rstn(rstn)
  );



    
endmodule