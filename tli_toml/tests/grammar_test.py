import pytest
import rtoml as toml
import tli_toml.grammar as grammar
from schema import SchemaError,SchemaMissingKeyError
from pathlib import Path

@pytest.mark.parametrize("filename",[
   "tests/testfiles/ex2/interfaces/apb.toml",
   "tests/testfiles/ex1/interfaces/apb.toml",
   "tests/testfiles/ex1/interfaces/ahb.toml",
   "tests/testfiles/ex1/interfaces/vgb.toml",
])
def test_ttgt0001_sanity_interfaces(filename):
    # walk through as many examples and attempt to validate
    toml_file = toml.load(Path(filename))
    res = grammar.interface_schema.validate(toml_file)



@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex2/blocks/block_b.toml",
    "tests/testfiles/ex2/blocks/block_d.toml",
    "tests/testfiles/ex2/blocks/block_a.toml",
    "tests/testfiles/ex2/blocks/block_c.toml",
    "tests/testfiles/ex2/blocks/block_e.toml",
    "tests/testfiles/ex1/blocks/block_b.toml",
    "tests/testfiles/ex1/blocks/block_a.toml",
])
def test_ttgt0002_sanity_blocks(filename):
    # walk through as many examples and attempt to validate
    toml_file = toml.load(Path(filename))
    res = grammar.block_schema.validate(toml_file)    


@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/sanity_broken_toml.toml",
])
def test_ttgt0003_sanity_blocks_should_fail(filename):
    toml_file = toml.load(Path(filename))
    with pytest.raises(SchemaError):
        res = grammar.block_schema.validate(toml_file) 


@pytest.mark.parametrize("filename",[
    "tests/testfiles/ex1/top1.toml",
    "tests/testfiles/ex2/top5.toml",
])
def test_ttgt0004_sanity_toplevels(filename):
    toml_file = toml.load(Path(filename))
    res = grammar.toplevel_schema.validate(toml_file) 

@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/interface_mispell.toml",
])
def test_ttgt0005_broken_files(filename):
    toml_file = toml.load(Path(filename))
    with pytest.raises(SchemaMissingKeyError):
        res = grammar.interface_schema.validate(toml_file) 


@pytest.mark.parametrize("filename",[
    "tests/testfiles/broken/interface_missing_data.toml",
])
def test_ttgt0006_broken_files(filename):
    toml_file = toml.load(Path(filename))
    with pytest.raises(SchemaError):
        res = grammar.interface_schema.validate(toml_file) 


@pytest.mark.parametrize("filename",[
    "tests/testfiles/good/block_with_envvars.toml",
])
def test_ttgt0007_handles_env_vars(filename,monkeypatch:pytest.MonkeyPatch):
    monkeypatch.setenv("CMN_TOMLS","tests/testfiles/ex2/interfaces")
    toml_file = toml.load(Path(filename))   
    res = grammar.block_schema.validate(toml_file) 