create_clock -name "ggg_clk" -period 2.000 -waveform {0.0 1.0}

set_false_path -from [get_pins block_d_inst/o_ddd_en] -to [get_pins block_c1_inst/i_ddd_en]
set_multicycle_path 2 -from [get_pins block_d_inst/o_ddd_en] -to [get_pins block_c1_inst/i_ddd_en]
set_multicycle_path 2 -from [get_pins block_d_inst/o_ddd_en] -to [get_pins block_c2_inst/i_ddd_en]
