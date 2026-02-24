import pytest
from tli_toml.classes import *

import logging as log

from tli_toml.filehandler import TliFileHandler
from tli_toml.block_diagram import convert_toplevel_to_dot
@pytest.fixture()
def file_handler():
    thistlihandler = TliFileHandler()
    yield thistlihandler
    thistlihandler.data = {} 

@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex1/top1.toml",
    "tests/testfiles/ex2/top5.toml",
    "tests/testfiles/ex4/top6.toml"
])
def test_bdtl0001_sanity(filename,file_handler,tmpdir):
    toplevel = TopLevel(filename)
    
    vlog = toplevel.to_verilog()
    dot = convert_toplevel_to_dot(toplevel)

    # write the result to a temporaray file and attempt to reopen it with tli_rust
    with open(f"{tmpdir}/bdtl0001_{toplevel.name}.dot",'w') as fd:
        fd.write(dot)

    pass
