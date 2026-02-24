import pytest
from tli_toml.classes import *

import logging as log
from tli_toml.filehandler import TliFileHandler

@pytest.fixture
def file_handler():
    thistlihandler = TliFileHandler()
    yield thistlihandler
    thistlihandler.data = {} 


@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex2/interfaces/apb.toml",
    "tests/testfiles/ex1/interfaces/apb.toml",
    "tests/testfiles/ex1/interfaces/ahb.toml",
    "tests/testfiles/ex1/interfaces/vgb.toml",
])
def test_tcif0001_sanity(filename,file_handler):
    interface = Interface(filename)
    pass



@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/interface_2ndstage_missing_port.toml",
])
def test_tcif0002_brokenfile(filename,file_handler):
    with pytest.raises(ValueError):
        interface = Interface(filename)

@pytest.mark.parametrize("filename, parameters",[
    ("tests/testfiles/ex2/interfaces/apb.toml",{"data_width":32}),
    ("tests/testfiles/ex1/interfaces/apb.toml",{}),
    ("tests/testfiles/ex1/interfaces/ahb.toml",{"data_width":32}),
    ("tests/testfiles/ex1/interfaces/vgb.toml",{}),
])
def test_tcif0003_toportdata(filename,parameters,file_handler):
    interface = Interface(filename)
    portdata = interface.to_portdata("master",parameters)  

    assert 1

@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex2/blocks/block_b.toml",
    "tests/testfiles/ex2/blocks/block_d.toml",
    "tests/testfiles/ex2/blocks/block_a.toml",
    "tests/testfiles/ex2/blocks/block_c.toml",
    "tests/testfiles/ex2/blocks/block_e.toml",
    "tests/testfiles/ex1/blocks/block_b.toml",
    "tests/testfiles/ex1/blocks/block_a.toml",
])
def test_tcbf0001_sanity(filename,file_handler):
    block = Block(filename)
    pass

@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/block_2ndstage_wrong_clock.toml",
])
def test_tcbf0002_brokenfile(filename,file_handler):
    with pytest.raises(ValueError):
        interface = Block(filename)



@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex2/top5.toml",
])
def test_tctf0001_sanity(filename,file_handler):
    toplevel = TopLevel(filename)
    pass

@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/toplevel_wrong_include_part1.toml",
])
def test_tctf0002_wrong_include(filename,file_handler):
    with pytest.raises(KeyError,match="tli_version"):
            toplevel = TopLevel(filename)

@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/toplevel_unkown_constraints.toml",
])
def test_tctf0003_unknown_constraints(filename,file_handler):
    with pytest.raises(ValueError,match="failed second stage validation"):
            toplevel = TopLevel(filename)


# # commented out, need to fix code.
@pytest.mark.parametrize("filename",[
    "tests/testfiles/good/top_more_thanone_include_part1.toml",
])
def test_tctf0004_multiple_includes(filename,file_handler):
    toplevel = TopLevel(filename)
    pass

@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/toplevel_include_keyoverwrite_part1.toml",
])
def test_tctf0005_include_overwrite(filename,file_handler):
    with pytest.raises(ValueError,match="key overwrite"):
        toplevel = TopLevel(filename)
    pass

# testing that external validate callback works, by failing. 
def test_tc0001_validate_cb():
    def example_cb(this_toml:dict):
        return this_toml['tli_version']!="0.1.0"


    with pytest.raises(ValueError,match="failed second stage validation") :
        block = Block("tests/testfiles/ex2/blocks/block_b.toml",example_cb)
    with pytest.raises(ValueError,match="failed second stage validation"):
        interface = Interface("tests/testfiles/ex2/interfaces/apb.toml",example_cb)
    with pytest.raises(ValueError,match="failed second stage validation"):
        top = TopLevel("tests/testfiles/ex2/top5.toml",example_cb)
    




@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/hashing_issue/top5.toml",
])
def test_tctf0006_samefilename_different_paths(filename,file_handler):
    with pytest.raises(FileExistsError):
        toplevel = TopLevel(filename)



    
@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/toplevel_unkown_parameter.toml",
    "tests/testfiles/broken/toplevel_missing_param_in_block.toml"
])
def test_tctf0007_nonexistant_parameter(filename,file_handler):
    with pytest.raises(ValueError):
        toplevel = TopLevel(filename)
