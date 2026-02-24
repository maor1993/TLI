# tli_toplevel_gen.py
# Written by: Maor Malka
# Purpose: takes a toplevel toml file and generates all required files derived from said toml.
# this includes: 
# toplevel verilog file
# black boxes for empty block files
# list files for compilation
# sdc files for constraints 

import logging as log
import tli_toml.classes as tli
from tli_toml.filehandler import TliFileHandler
import argparse
from pathlib import Path
import os
import sys

filepath = Path(__file__).resolve()
sys.path.append(str(filepath.parent.parent))
from logging_utils import configure_logger

def programArgs() -> argparse.ArgumentParser:
    arg = argparse.ArgumentParser()
    arg.add_argument('--no_bb', required=False, action="store_true",
                      help="Skip generation of blackboxes")
    arg.add_argument('-v', '--verbose', required=False,
                     action="store_true", help="print more info")
    arg.add_argument('-o', "--output", required=True,
                     type=str, help="folder output path")
    arg.add_argument('filename', type=str,
                     help="input toplevel.toml file")
    arg.epilog = "FOR NEW USERS: under templates of this tool you can find example tomls to use!"
    return arg



if __name__ == "__main__":
    argsp = programArgs()
    args = argsp.parse_args()
    level = log.DEBUG if args.verbose else log.INFO

    username = os.getenv('USER')

    configure_logger(level,"tli_toplevel_gen",username)


    filehandler = TliFileHandler()


    log.debug(f"running file from path {args.filename}")

    try:
        log.info("generating top level")
        toplevel = tli.TopLevel(args.filename)
        toplevel_vlogtext = toplevel.to_verilog()

        with open(f"{args.output}/{toplevel.name}.v",'w') as fd:
            fd.write(toplevel_vlogtext)
        

        log.info("checking for required black boxes to generate")
        # TODO: might upstream this to the package.


        if not args.no_bb:
            blocks_used = set([filehandler[x['module']] for x in toplevel.instances.values()])
            for block in blocks_used:
                block = block[0]
                if block.file_path['path'] == "":
                    log.debug(f"block {block.name} is a blackbox")
                    block_vlog = block.to_verilog()
                    with open(f"{args.output}/{block.name}.v",'w') as fd:
                        fd.write(block_vlog)
        else:
            log.info("skipping black box generation")

    except Exception as e:
        log.error(e,exc_info=args.verbose)
        exit(1)

    log.info("done!")


