# toml_base.py
# Written by: Maor Malka
# Purpose: base class for all the file types
import logging as log
from typing import Union
from hashlib import sha1
from os.path import expandvars

class TomlBaseClass():
    def _validate():
        pass
    
    @staticmethod
    def hash_file(path:str) -> str:
        expanded = expandvars(path)
        data = open(expanded,'rb').read()
        return sha1(data).hexdigest()

    def find_port_in_toml(self,connection:str) -> Union[str,None]:
        # remove from connection only the part that we can check for
        clean = connection.split('.')[-1].split('[')[0]

        found = clean in self.ports         

        return clean if found else None
    def get_port_data(self,portname:str) -> dict:
        return self.ports[portname]

    def solve_requires(self,requiresdict:dict):
        # for each requested interface/block, we check the requires dict and translate the value with refference...?
        # when using dictonaries in python, an equal sign is not a copy! thus we will be reffercning the same data.

        # handle the interfaces
        # we will create a new dictonary as we're changing the keys.
        newinterfaces = {}
        for k in self.requires['interfaces']:
            # get the refference from the key
            interface =  requiresdict.get(k)

            if interface is None:
                raise FileNotFoundError(f"interface {k} was not loaded")
        
            newinterfaces[interface.name] = interface
        
        self.requires['interfaces'] = newinterfaces


        # handle the blocks
        newblocks = {}
        for k in self.requires['blocks']:
            # get the refference from the key
            block =  requiresdict.get(k)

            if block is None:
                raise FileNotFoundError(f"Block {k} was not loaded")
        
            newblocks[block.name] = block
        
        self.requires['blocks'] = newblocks
            

    def to_verilog(self) -> str:
        return ""

# when using include files, this helps us merge unto subdictionaries
def merge_subdict(this_toml:dict,new_toml:dict,key:str):
    # if the key does not exist in the target toml, we can update immidiately, else we need to merge it
    ttd = this_toml.get(key)
    ntd = new_toml.get(key)
    
    if (ttd is not None )and (ntd is not None):
        # before merging, we need to ensure we're not redefing any subkeys.

        if isinstance(ntd,dict):
            same = ttd.keys() & ntd.keys()

            if same:
                log.error(f"file included attempted to overwrite the key {key}.{same}")
                raise ValueError("key overwrite")

        this_toml[key].update(ntd)
    elif ntd is not None:
        this_toml[key] = ntd
    #else do nothing.

    