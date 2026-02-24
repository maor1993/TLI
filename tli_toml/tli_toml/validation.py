# validation.py
# Written by: Maor Malka
# Purpose: 2nd step of validation for tli toml files, which now depend on the defined information
from typing import Dict,List,Union
import logging as log
import re 

param_regex = re.compile(r'[a-zA-Z_]+')


#ensures an occurance of a parameter in texts reffers to an existant parameter
def validate_parameters_usage(known_params: dict, data:Union[int,str,List[Union[str,int]],dict]):
    #if this is a number, we can skip.
    if isinstance(data,int):
        return True
    
    # case two, if the data is an array of values, we need to validate each one, m*n.
    elif isinstance(data,list):
        for d in data:
          if validate_parameters_usage(known_params,d) is False:
                 log.error(f"uknown parameter used in {data}")

    # case three, if the data is a dict, as in, a override of parameters, we also walk the keys.
    elif isinstance(data,dict):
        for k,v in data.items():
            if validate_parameters_usage(known_params,v) is False:
                 log.error(f"uknown parameter used in {data}")

    # case four, a single string iterate over the parameters and check if any of them appear in the text.
    elif isinstance(data,str):
        # ensure that this string contains parameters and is not just a basic equation
        if param_regex.match(data):
            if any([x in data for x in known_params]) is False:
                log.error(f"uknown parameter used in {data}")
                return False
        else:
            return True
   
    return True



# validate modport, ensures that all ports defined in interface have a defined modport, and no extra ports exist, 
# highier preference for defined ports 
def validate_modport(ports:dict ,modports:dict,modportname:str):
    # compare the two dict keys to ensure that there are no missing keys
    missing_keys = ports.keys()^modports.keys()

    if missing_keys != set():
        log.error(f"modport {modportname} is missing the following keys:\n {missing_keys}")
        return False
    return True


def validate_constraints(net:List[Dict],constraints:dict):
    for conn in net:
        if conn.get('constraints') is not None:
            if conn['constraints']['type'] not in constraints:
                log.error(f"unknown constraint type: {conn['constraints']['type']} in net {net}")
                return False
            
    return True