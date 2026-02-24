import pytest
from tli_toml.classes import *

import logging as log
from tli_toml.filehandler import TliFileHandler
from tli_rust import VlogTreeTools
import re
@pytest.fixture()
def file_handler():
    thistlihandler = TliFileHandler()
    yield thistlihandler
    thistlihandler.data = {} 






@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex2/blocks/block_b.toml",
    "tests/testfiles/ex2/blocks/block_d.toml",
    "tests/testfiles/ex2/blocks/block_a.toml",
    "tests/testfiles/ex2/blocks/block_c.toml",
    "tests/testfiles/ex2/blocks/block_e.toml",
    "tests/testfiles/ex1/blocks/block_d.toml",
])
def test_vgbb0001_sanity(filename,file_handler,tmpdir):
    block = Block(filename)
    
    vlog = block.to_verilog()
    with open(f"{tmpdir}/vgbb0001_{block.name}.v",'w') as fd:
        fd.write(vlog)

    module = VlogTreeTools(f"{tmpdir}/vgbb0001_{block.name}.v")
    pass



@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex1/top1.toml",
    "tests/testfiles/ex2/top5.toml",
    "tests/testfiles/ex3/top6.toml",
    "tests/testfiles/ex4/top6.toml",
    "tests/testfiles/good/top1_with_trim.toml",
    "tests/testfiles/ggg/ggg.toml"
])
def test_vgtl0001_sanity(filename,file_handler,tmpdir):
    toplevel = TopLevel(filename)
    
    vlog = toplevel.to_verilog()

    # write the result to a temporaray file and attempt to reopen it with tli_rust
    with open(f"{tmpdir}/vgtl0001_{toplevel.name}.v",'w') as fd:
        fd.write(vlog)
    
    module = VlogTreeTools(f"{tmpdir}/vgtl0001_{toplevel.name}.v")
    pass


@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex1/top1.toml",
    "tests/testfiles/ex2/top5.toml",
])
def test_vgtl0002_benchmark(filename,file_handler,benchmark):
    @benchmark
    def this_func():
        toplevel = TopLevel(filename)
        vlog = toplevel.to_verilog()





@pytest.mark.parametrize("filename,errtype, errtext",[
("tests/testfiles/broken/toplevel_circular_include.toml",ValueError,"circular include detected."),
("tests/testfiles/broken/toplevel_concat_interface.toml",ValueError,"node .* of net m_ddd_en attempted to concat an interface"),
("tests/testfiles/broken/toplevel_interface_ref_that_not_exist.toml",ValueError,"failed to find node .*"),
("tests/testfiles/broken/toplevel_not_exists.toml",ValueError,"net .* referrenced node .* do not exist"),
("tests/testfiles/broken/toplevel_overwrite.toml",ValueError,"node .* of net .* overwrites currently set connection .*"),
("tests/testfiles/broken/toplevel_unkown_instance.toml",ValueError,"node .* of net .* did not match any instances"),
("tests/testfiles/broken/toplevel_missing_requires.toml",IndexError,"attempted to use module block_c, but it was not loaded, did you forget a 'requires'?"),
("tests/testfiles/broken/toplevel_1intf_1port.toml",ValueError,"net .* attempted to connect the following types together: .*"), 
("tests/testfiles/broken/toplevel_2different_infs.toml",ValueError,"net .* attempted to connect the following types together: .*"),
("tests/testfiles/broken/top_with_net_overwrite.toml",ValueError,"Net overwrite occured for nets: .*"),
("tests/testfiles/broken/toplevel_packedarray_more_dimms.toml",ValueError,"node .* attempted to access a 2d .* 3d .*"),
("tests/testfiles/broken/top_clock_into_port.toml",ValueError,"net .* attempted to connect the following types together:.* "),
("tests/testfiles/broken/toplevel_parameter_not_in_step.toml",ValueError,"parameter DATA_WIDTH for block .* is outside of legal values: .*"),
("tests/testfiles/broken/toplevel_concat_missing_toplevel.toml",ValueError,".* is top level and concat, but .* is not written in concat list"),
("tests/testfiles/broken/toplevel_concat_wrong_size.toml",ValueError,"attempt to concat to top level port .* greather/smaller than concated data .*"),
("tests/testfiles/broken/toplevel_missing_bit_in_generated_wire.toml",ValueError,"wire access at net .* of .* is outside of range of .*"),
# ("tests/testfiles/broken/toplevel_multiple_wires_to_output.toml",ValueError,".* is top level and concat, but .* is not written in concat list"),
    ])
def test_vgtl0003_brokenfiles(filename,errtype,errtext,file_handler):
    with pytest.raises(errtype,match=errtext):
        toplevel = TopLevel(filename)
        vlog = toplevel.to_verilog()
        pass



@pytest.mark.parametrize("filename",[
    "tests/testfiles/good/top5_with_envvars.toml",
])
def test_vgtl0004_with_envvars(filename,file_handler,monkeypatch:pytest.MonkeyPatch):
    monkeypatch.setenv("CMN_TOMLS","tests/testfiles/ex2")
    toplevel = TopLevel(filename)
    vlog = toplevel.to_verilog()

    pass





@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex2/top5.toml",
    "tests/testfiles/good/top5_with_unconnected_nets.toml",
])
def test_vgtl0005_report_uncconected_sanity(filename,file_handler):

    toplevel = TopLevel(filename)
    vlog = toplevel.to_verilog()

    unconnected = toplevel.report_unconnected_nets()

    pass

@pytest.mark.parametrize("filename",[
    "tests/testfiles/good/top5_with_unconnected_nets.toml",
])
def test_vgtl0006_report_uncconected_should_fail(filename,file_handler):

    toplevel = TopLevel(filename)
    with pytest.raises(SyntaxError):
        unconnected = toplevel.report_unconnected_nets()

    pass
