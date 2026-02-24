# tli_vlog2toml.py
# Written by: Maor Malka
# Purpose: gives the user a starting point to covert a verilog module into its corresponding toml


from tli_rust import VlogTreeTools,PortData,Direction
from tli_toml.vlog_templates import convert_vlog_value_to_number
import logging as log
import argparse
import os
from datetime import datetime
import re
from typing import Tuple,List
from pathlib import Path

import sys
filepath = Path(__file__).resolve()
sys.path.append(str(filepath.parent.parent))
from logging_utils import configure_logger,format_error_context


CLK_REGEX = r"[A-Za-z_]*clk[A-Za-z_0-9]*"
RESET_REGEX = r"[A-Za-z_]*(rst|reset)[A-Za-z_0-9]*"
EN_REGEX = r"[A-Za-z_]*(en)[A-Za-z_0-9]*"

def programArgs() -> argparse.ArgumentParser:
    arg = argparse.ArgumentParser()
    arg.add_argument('--module', required=False, type=str, default=None,
                      help="if this file has multiple modules, give the name of the module to generate")
    arg.add_argument('-v', '--verbose', required=False,
                     action="store_true", help="print more info")
    arg.add_argument('-o', "--output", required=True,
                     type=str, help="folder output path")
    arg.add_argument('filename', type=str,
                     help="input toplevel.toml file")
    return arg

def convert_port_width_to_str(width:List[str]) -> str:
    values = []
    for itm in width:
        if itm.isnumeric():
            values.append(int(itm))
        else:
             values.append(itm)
    return str(values)


def parameters_to_toml(parameters:dict) -> str:
    toml_inline_table = ""
    for key,val in parameters.items():
        try:
            valtowrite = convert_vlog_value_to_number(val)
            toml_inline_table += f"{key} = {{min={valtowrite}}}\n"
        except ValueError:
            toml_inline_table += f'{key}= {{attributes=["dont_touch"]}}\n'
    return toml_inline_table

def ports_to_toml(ports:list[PortData]) -> str:
    ports_str = ""

    for val in ports:
        
        

        if bool(re.search(CLK_REGEX,val.net_name)) & (val.direction == Direction.Input):
            log.debug(f"found clock {val.net_name}")
            ports_str += f'{val.net_name} = {{type="clock",freq="",width={convert_port_width_to_str(val.width)},direction="{str(val.direction)}"}} # Please fill frequency in Mhz\n'
        elif bool(re.search(RESET_REGEX,val.net_name)) & (val.direction == Direction.Input):
            log.debug(f"found reset {val.net_name}")
            ports_str += f'{val.net_name} = {{type="reset",clock="",width={convert_port_width_to_str(val.width)},direction="{str(val.direction)}"}} # Please fill asscociated clock if needed\n'
        elif bool(re.search(EN_REGEX,val.net_name)) & (val.direction == Direction.Input):
            log.debug(f"found enable {val.net_name}")
            ports_str += f'{val.net_name} = {{type="reset",clock="",width={convert_port_width_to_str(val.width)},direction="{str(val.direction)}"}} # Please fill asscociated clock\n'
        else:
            log.debug(f"found port {val.net_name}")
            ports_str += f'{val.net_name} = {{type="port",width={convert_port_width_to_str(val.width)},direction="{str(val.direction)}"}}\n'

    return ports_str
    



def create_block_from_verilog(path:Path,module_hint:str) -> Tuple[str,str]:
    # load the file
    try:
        vlog_file = VlogTreeTools(str(path))
    except SyntaxError as e:
        #TODO: improve tli rust error serving so we don't have to do this kombina
        parserline = e.msg.splitlines()[-1]
        data = re.search(r'Some\(\("(\S+)", (\d+)\)\)',parserline)
        raise SyntaxError(format_error_context(path,int(data.group(2))))

    modules = vlog_file.get_modules()

    if module_hint is None:
        if len(modules) != 1:
            raise ValueError("Found multiple modules in file, please define --module")
        else:
            module_hint = modules[0]

    
    ports = vlog_file.get_ports(module_hint)
    parameters = vlog_file.get_parameters(module_hint)

    # start constructing the dictonary which will then be dumped to a toml
    parameters = parameters_to_toml(parameters)
    ports = ports_to_toml(ports)



    toml_as_str = f"""
# THIS FILE WAS AUTOMATTICALY GENERATED USING tli_vlog2toml
# created on: {datetime.now():%B %d, %Y %H:%M:%S}
tli_version = "0.1.0"
name = "{module_hint}"

[requires]

[properties.parameters]
{parameters}

[properties.ports]
{ports}

[data.file_path]
path = "{path.parts[-1]}"

[data.depends.revs]
v1 = {{path="{path.parent.absolute()}",build_type="list",default=true}}
"""

    return (toml_as_str,module_hint)



if __name__ == "__main__":
    argsp = programArgs()
    args = argsp.parse_args()
    level = log.DEBUG if args.verbose else log.INFO

    username = os.getenv('USER')

    configure_logger(level,"tli_vlog2toml",username)

    log.debug(f"running file from path {args.filename}")
    
    try:
        toml,name = create_block_from_verilog(Path(args.filename),args.module)
        with open(f"{args.output}/{name}.toml",'w') as fd:
            fd.write(toml)
    except Exception as e:
        log.error(e)
        exit(1)


    log.info("done!")