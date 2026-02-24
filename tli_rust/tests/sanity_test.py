import tli_rust
import pytest

def compare_portdata_to_dict(data:tli_rust.PortData,check:dict) -> bool:
    return all(((data.net_name==check['net_name']),
               (data.width==check['width']),
               (check['direction'] in str(data.direction))))




def test_vtgp0001_sanity():
    expected_results = [
        {"net_name":"top1_apb_prdata" ,"width":["32"],"direction":"output"},
        {"net_name":"top1_apb_pready" ,"width":["1"] ,"direction":"output"},
        {"net_name":"top1_apb_slverr" ,"width":["1"] ,"direction":"output"},
        {"net_name":"top1_apb_paddr"  ,"width":["10"],"direction":"input"},
        {"net_name":"top1_apb_pstrb"  ,"width":["4"] ,"direction":"input"},
        {"net_name":"top1_apb_pwrite" ,"width":["1"] ,"direction":"input"},
        {"net_name":"top1_apb_psel"   ,"width":["1"] ,"direction":"input"},
        {"net_name":"top1_apb_penable","width":["1"] ,"direction":"input"},
        {"net_name":"top1_apb_pwdata" ,"width":["32"] ,"direction":"input"},
        {"net_name":"i_ddd_en"        ,"width":["5"] ,"direction":"input"},
        {"net_name":"i_ddd_trig"      ,"width":["1"] ,"direction":"input"},
        {"net_name":"o_output1"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"o_output2"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"o_output3"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"en"              ,"width":["1"] ,"direction":"input"},
        {"net_name":"clk"            ,"width":["1"] ,"direction":"input"},
        {"net_name":"rstn"            ,"width":["1"] ,"direction":"input"},
    ]


    vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/io_001.v")
    res = vtt.get_ports("block_c")
    assert len(res)==len(expected_results)
    result = tuple(compare_portdata_to_dict(x,y) for (x,y) in zip(res,expected_results))
    assert all(result)

def test_vtgp0002_multimodule_nonansi():

    expected_results = [
        {"net_name":"A" ,"width":["1"],"direction":"input"},
        {"net_name":"B" ,"width":["1"] ,"direction":"input"},
        {"net_name":"Z" ,"width":["1"] ,"direction":"output"},
    ]
    vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/multi_module001.v")
    res = vtt.get_ports("SC8T_AN2X1P5_CSC24L")
    assert len(res)==len(expected_results)
    result = tuple(compare_portdata_to_dict(x,y) for (x,y) in zip(res,expected_results))
    assert all(result)

def test_vtgp0003_nonansi():
    expected_results = [
        {"net_name":"clk"         ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"reset_n"     ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"clk_uart"    ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"reset_uart_n","width":["1"] ,"direction":"input"} ,
        {"net_name":"uart_sin"    ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"uart_sout"   ,"width":["1"] ,"direction":"output"},
        {"net_name":"uart_rts"    ,"width":["1"] ,"direction":"output"},
        {"net_name":"uart_dtr"    ,"width":["1"] ,"direction":"output"},
        {"net_name":"uart_cts"    ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"uart_dsr"    ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"uart_dcd"    ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"apb_irq"     ,"width":["1"] ,"direction":"output"},
        {"net_name":"apb_prdata"  ,"width":["32"],"direction":"output"},
        {"net_name":"apb_pready"  ,"width":["1"] ,"direction":"output"},
        {"net_name":"apb_slverr"  ,"width":["1"] ,"direction":"output"},
        {"net_name":"apb_paddr"   ,"width":["4"] ,"direction":"input"} ,
        {"net_name":"apb_pstrb"   ,"width":["4"] ,"direction":"input"} ,
        {"net_name":"apb_pwrite"  ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"apb_psel"    ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"apb_penable" ,"width":["1"] ,"direction":"input"} ,
        {"net_name":"apb_pwdata"  ,"width":["32"] ,"direction":"input"} ,
    ]
    vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/nonansi_002.v")
    res = vtt.get_ports("uart")
    assert len(res)==len(expected_results)
    result = tuple({y['net_name']:compare_portdata_to_dict(x,y)} for (x,y) in zip(res,expected_results))
    assert all(result)


def test_vtgp0004_err_notfound():
    with pytest.raises(ValueError):
        vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/nonansi_002.v")
        res = vtt.get_ports("jeff")

def test_vtgp0005_err_parse():
    with pytest.raises(SyntaxError):
        vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/broken_nonansi_001.v")
        res = vtt.get_ports("SC8T_AN2X1P5_CSC24L")

def test_vtgp0006_packed():
    expected_results = [
        {"net_name":"top1_apb_prdata" ,"width":["2","4","16","32"],"direction":"output"},
        {"net_name":"top1_apb_pready" ,"width":["1"] ,"direction":"output"},
        {"net_name":"i_ddd_en"        ,"width":["16","5"] ,"direction":"input"},
        {"net_name":"i_ddd_trig"      ,"width":["1"] ,"direction":"input"},
        {"net_name":"o_output1"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"o_output2"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"o_output3"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"en"              ,"width":["1"] ,"direction":"input"},
        {"net_name":"clk"            ,"width":["1"] ,"direction":"input"},
        {"net_name":"rstn"            ,"width":["1"] ,"direction":"input"},
    ]
    vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/io_packed002.v")
    res = vtt.get_ports("block_c")
    assert len(res)==len(expected_results)
    result = tuple({y['net_name']:compare_portdata_to_dict(x,y)} for (x,y) in zip(res,expected_results))
    assert all(result)

def test_vtgp0007_packed():
    expected_results = [
        {"net_name":"top1_apb_prdata" ,"width":["16","32"],"direction":"output"},
        {"net_name":"top1_apb_pready" ,"width":["1"] ,"direction":"output"},
        {"net_name":"i_ddd_en"        ,"width":["5"] ,"direction":"input"},
        {"net_name":"i_ddd_trig"      ,"width":["1"] ,"direction":"input"},
        {"net_name":"o_output1"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"o_output2"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"o_output3"       ,"width":["1"] ,"direction":"output"},
        {"net_name":"en"              ,"width":["1"] ,"direction":"input"},
        {"net_name":"clk"            ,"width":["1"] ,"direction":"input"},
        {"net_name":"rstn"            ,"width":["1"] ,"direction":"input"},
    ]

    vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/io_packed001.v")
    res = vtt.get_ports("block_c")
    assert len(res)==len(expected_results)
    result = tuple({y['net_name']:compare_portdata_to_dict(x,y)} for (x,y) in zip(res,expected_results))
    assert all(result)

def test_vtgp0008_parameters():
    expected_results = [
        {"net_name":"top1_apb_prdata" ,"width":["DATA_WIDTH-1-0+1"],"direction":"output"},
        {"net_name":"en"              ,"width":["1"] ,"direction":"input"},
        {"net_name":"clk"            ,"width":["1"] ,"direction":"input"},
        {"net_name":"rstn"            ,"width":["1"] ,"direction":"input"},
    ]

    expected_params ={"DATA_WIDTH":"32"}

    vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/parameters_001.v")
    res = vtt.get_ports("block_c")
    parameters = vtt.get_parameters("block_c")
    assert len(res)==len(expected_results)
    assert expected_params==parameters
    result = tuple({y['net_name']:compare_portdata_to_dict(x,y)} for (x,y) in zip(res,expected_results))
    assert all(result)

def test_vtgp0009_brokenfile():
    with pytest.raises(SyntaxError):
        vtt = tli_rust.VlogTreeTools("tests/testfiles/vlog/reallybroken_001.v")

def test_vtpd0001_constructor():
    myport= tli_rust.PortData("jeff",["1"],tli_rust.Direction.Input)


def test_vtpd0002_compare():
    myport1= tli_rust.PortData("jeff",["1"],tli_rust.Direction.Input)
    myport2= tli_rust.PortData("jeff",["1"],tli_rust.Direction.Output)

    assert myport1 != myport2


