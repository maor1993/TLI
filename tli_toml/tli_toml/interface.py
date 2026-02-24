# interface.py
# Written by: Maor Malka
# Purpose: class for an interface object
from tli_toml.toml_base import TomlBaseClass
from tli_toml.grammar import interface_schema
from tli_toml.validation import validate_parameters_usage,validate_modport
import logging as log
import rtoml
from pathlib import Path
from tli_rust import PortData,Direction
from tli_toml.utils import solve_parameters,load_toml
from typing import List

class Interface(TomlBaseClass):
    

    def _validate(this_toml:dict,extra_check) -> bool:
        # General note for the future, we can do key based access as we already validated the structure.

        # step 1: 
        # validate parameter usage.
        # in the case of interfaces, this is relevant for port widths.
        for port,data in this_toml['properties']['ports'].items():
            log.debug(f"running port {port}")
            if validate_parameters_usage(this_toml['properties'].get('parameters',{}),data['width']) is False:
                return False

        # step 2: 
        # validate modports correctness  
        for modport,data in this_toml['modport'].items():
            log.debug(f"running modport {modport}")
            if validate_modport(this_toml['properties']['ports'],data,modport) is False:
                return False
            
        if extra_check is not None:
            if extra_check(this_toml) is False:
                return False

        return True
    
    def __init__(self, path: str,extra_check=None) -> None:
        # attempt to read the toml file
        this_toml = load_toml(path)

        # 1st stage schema validaiton
        this_toml = interface_schema.validate(this_toml)

        # 2nd stage data validation
        if Interface._validate(this_toml,extra_check) is False:
            raise ValueError(f"{path} failed second stage validation")

        self.path = path
        self.name = this_toml['name']
        self.ports = this_toml['properties']['ports']
        self.parameters = this_toml['properties']['parameters']
        self.modports = this_toml['modport']

    def validate_parameter_choice(self,parameters:dict):
        for param in parameters:
            # get the parameter definition from file 
            cfg_param = self.parameters[param]
            has_max = "max" in cfg_param
            has_step = "step" in cfg_param

            # we have 4 cases, min only, min max, min step, min max step
            #always check for min value is it is non-optional
            if parameters[param] < cfg_param['min']:
                raise ValueError(f"parameter {param} for interface {self.name} is outside of min legal value {cfg_param['min']}")
            
            if not has_max and has_step:
                if (parameters[param]%cfg_param['step']) != 0:
                    raise ValueError(f"parameter {param} for interface {self.name} can only be in increments of {cfg_param['step']}")
            elif has_max:
                if parameters[param]>cfg_param['max']:
                    raise ValueError(f"parameter {param} for interface {self.name} is outside of max legal value {cfg_param['max']}")
                if has_step:
                    # note the + in the range is done to create an inclusive range.
                    allowed_values = range(cfg_param['min'],cfg_param['max']+cfg_param['step'],cfg_param['step'])
                    if parameters[param] not in allowed_values:
                        raise ValueError(f"parameter {param} for interface {self.name} is outside of legal values: {list(allowed_values)}")



    def to_portdata(self,modport:str,parameters:dict,prefix:str="") -> List[dict]:
        portdatalist = []
        modportdata = self.modports[modport]

        self.validate_parameter_choice(parameters)
        for name,data in self.ports.items():
            mpd = modportdata[name]
            direction = Direction.from_str(mpd['direction'])

            width = [solve_parameters(x,parameters,self.parameters) for x in data['width']] if isinstance(data['width'],list) else [solve_parameters(data['width'],parameters,self.parameters)]

            portdata = PortData(f"{prefix}_{name}",width,direction)
            portdatalist.append({"data":portdata,"default":data.get('default')}) #TODO: maybe convert this to typeddict...

        
        return portdatalist
    
    def get_default_parameters(self) -> dict:
        return {k:str(v['min']) for k,v in self.parameters.items()}
   
        