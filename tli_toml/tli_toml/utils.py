from tli_rust import PortData
from typing import Union,List
import logging as log
import copy
import re
import rtoml
from pathlib import Path
from os.path import expandvars
from tli_toml.safe_eval import SafeEvaluator

def solve_parameters(data:Union[int,str],parameters:dict,default:dict)->str:
    # update parameters dict with defaults for any non existant keys.
    for key, value in default.items():
        if key not in parameters:
            if "dont_touch" not in value.get('attributes',[]):
                parameters[key] = value['min']
    # solve the input 
    if isinstance(data,int):
        return str(data)
    elif data.isnumeric():
        return str(data)
    # parameters are text, we can't solve the 
    elif any([isinstance(x,str) for x in parameters.values()]):
        return str(data)
    else:
        params_cpy = copy.deepcopy(parameters)
        res = SafeEvaluator.eval(data,params_cpy)
        if res%1!=0:
            log.warning(f"Evaluation of {data} with parameters {parameters} resulted in fractional number {res}")
        res = int(res)

        return str(res)
    
def find_port(ports:list[PortData],connection:str,regex:Union[str,None]=None) -> List[str]:
    if regex is None:
        # needs to be exact in this case.
        return list(filter(lambda x: connection==x,[x.net_name for x in ports]))
    else: 
        finder = re.compile(regex)

    return list(filter(finder.search,[x.net_name for x in ports]))


def get_name_from_toml(path:str) -> str:
    # this is a naive approch, we're gonna raw dog the toml file, 
    # no validation and attempt to find the "name" key.
    # assuming its a valid toml it will have the key.
    this_toml = load_toml(path)

    try:
        name = this_toml['name']
    except KeyError as e:
        log.error(f"Invalid toml {path}")
        raise e

    return name


def load_toml(path:str):
    expanded = expandvars(path)
    return rtoml.load(Path(expanded))


def tli_logo() -> str:
    return """                                                      
           :+**************-+ +@@+ +-***************=           
          *@-: ........ .++  +.**:+ =======+=======**@          
          @:@@+@-----:@ %@@- +.%#.+ @@@@@@@@%@*@@@%@ @:         
          @:*#-%.:*#%=%%%@.@ #:%#:* @ @@@@@@###%.@@@ @:         
          @:+#-# @.#%###+::#@* ** *@=:##:=*.@+*****+ @:         
          @:@@-# @ @.%+*+++++++==+++++**=:@:%%*++.@@:@:         
          @:@@-%=@ @-@   ::    --   ..:   @:%:**.@*@ @:         
          @:-@.. - @-@  ...... .    @=    @:%@*@ @:+ @:         
          .  .   . --@  @@@@@@.@%   :     @:%-.@ @%#-.          
          .  .:.+= @-@  @@-@   @%   @++=  @:%+=@ @   .          
         .*.@-#*+-=*#+  #+-@.  @%   @*+-  %***:+.@ @-#:         
         @%-@@####@@ @% @#-@   @%   @*=- @% @@###*@@@+@-        
         .*.@-#+-.-**-  @#-@   @%   @*+=  *+**.#.@ @-*.         
             ..-+- @:*  @@-@   @@@@ @**+  @:%+-=                
          . @%=+:@:%:*     .    ... .     @ ::::::*= .          
          %. %:*.#:%:#  ****************  @:*=%@#==% %.         
          %.+@:==+ %:#    .           .   @:*+-@ #@@:%.         
          %.%@#+:*.%:#+:*..  .-**----==---++=+-@.%+% %.         
          %.-@@*#+*+ ==##: -@= == =@::-------#.@.%:= %.         
          %.@##.@ .+:@@##* * :.##.: @ *+*##= *@%:%:= %.         
          %.@@@+@  .:::::::  #:==:# .@@@=%.+====@.%@ %.         
          +*#*%:=::::::::::. @-==-@  *#-:%#+::::* #%-@          
           :===============:- *%%* -:===============-           
                               ::                                                                                         
"""