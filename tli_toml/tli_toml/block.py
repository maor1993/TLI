# block.py
# Written by: Maor Malka
# Purpose: class for an interface object
from tli_toml.toml_base import TomlBaseClass
from tli_toml.grammar import block_schema
from tli_toml.validation import validate_parameters_usage
import logging as log
import rtoml
from pathlib import Path
from typing import List
from tli_rust import PortData,Direction,VlogTreeTools
from tli_toml.vlog_templates import VerilogModule
from tli_toml.filehandler import TliFileHandler
from tli_toml.interface import Interface
from tli_toml.utils import solve_parameters,get_name_from_toml,load_toml,find_port
from os.path import expandvars,isabs

class Block(TomlBaseClass):
    

    def _validate(this_toml:dict,extra_check) -> bool:
        # step 1: 
        # validate parameter usage.
        # in the case of interfaces, this is relevant for port widths.

        all_clock_names = dict(filter(lambda x: x[1]['type']=="clock" ,this_toml['properties'].get('ports').items())).keys()

        for port,data in this_toml['properties']['ports'].items():
            log.debug(f"running port {port}")

            width_correct = validate_parameters_usage(this_toml['properties'].get('parameters',{}),data.get('width',{}))
            params_correct = validate_parameters_usage(this_toml['properties'].get('parameters',{}),data.get('parameters',{}))
            clock_correct = validate_parameters_usage(all_clock_names,data.get('clock',None))

            if all([params_correct,clock_correct,width_correct]) is False:
                return False

        # call extra checker 
        # in this case we expect the extra checker to perform the following using dynamic data:
        # check that all are types of ports are actual interfaces, and the directions are defined.
        if extra_check is not None:
            if extra_check(this_toml) is False:
                return False
            

        return True
    
    def __init__(self, path: str,extra_check=None) -> None:
        # attempt to read the toml file
        this_toml = load_toml(path)
        
        # 1st stage schema validaiton
        this_toml = block_schema.validate(this_toml)

        # 2nd stage data validation
        if Block._validate(this_toml,extra_check) is False:
            raise ValueError(f"{path} failed second stage validation")

        # export to class the information from toml
        self.path = path
        self.name = this_toml['name']
        self.ports = this_toml['properties']['ports']
        self.parameters = this_toml['properties'].get('parameters',{})
        self.file_path = this_toml['data']['file_path']
        self.revs = this_toml['data'].get('depends',{}).get('revs',{})
        self.vlogfile = None
        self.vlogfile_ports = None


        tlifilehandler = TliFileHandler()
        for file in this_toml.get('requires',{}).get('interfaces',[]):
            name = get_name_from_toml(file)
            if name not in tlifilehandler:
                log.debug(f"adding interface {file}")
                intf = Interface(file)
                file_hash = TomlBaseClass.hash_file(file)
                tlifilehandler[intf.name] = (intf,file_hash)
            else:
                # compare hashes to see if somehow we reffered to two different files with the same name
                file_hash = TomlBaseClass.hash_file(file)
                if tlifilehandler[name][1] != file_hash:
                    raise FileExistsError(f"Attempted to use two different tomls with the same name\n \
                        Original file path: {tlifilehandler[name][0].path}\n \
                        New file path : {file}")   
                

        if self.revs:
            for rev in self.revs:
                self.compare_block2vlog(rev)
        else:
            self.compare_block2vlog("")

    def validate_parameter_choice(self,parameters:dict):
        for param in parameters:
            # get the parameter definition from file 
            cfg_param = self.parameters[param]
            if "min" not in cfg_param:
                # we're skipping string or freeform parameters
                continue
            has_max = "max" in cfg_param
            has_step = "step" in cfg_param


            # we have 4 cases, min only, min max, min step, min max step
            #always check for min value is it is non-optional
            if parameters[param] < cfg_param['min']:
                raise ValueError(f"parameter {param} for block {self.name} is outside of min legal value {cfg_param['min']}")
            
            if not has_max and has_step:
                if (parameters[param]%cfg_param['step']) != 0:
                    raise ValueError(f"parameter {param} for block {self.name} can only be in increments of {cfg_param['step']}")
            elif has_max:
                if parameters[param]>cfg_param['max']:
                    raise ValueError(f"parameter {param} for block {self.name} is outside of max legal value {cfg_param['max']}")
                if has_step:
                    # note the + in the range is done to create an inclusive range.
                    allowed_values = range(cfg_param['min'],cfg_param['max']+cfg_param['step'],cfg_param['step'])
                    if parameters[param] not in allowed_values:
                        raise ValueError(f"parameter {param} for block {self.name} is outside of legal values: {list(allowed_values)}")


    def to_portdata(self,parameters:dict) -> List[dict]:

        # validate choosen parameters:
        self.validate_parameter_choice(parameters)

        if self.file_path['path'] == "":
            # this is a black box, we will generate our own port data

            tlifilehandler = TliFileHandler()
            portdatalist = []

            for name,data in self.ports.items():
                log.debug(f"running port: {name}")
                if data['type'] in ("port","clock","reset"):
                    direction = Direction.from_str(data['direction'])
                    width = [solve_parameters(x,parameters,self.parameters) for x in data['width']]\
                        if isinstance(data['width'],list) else \
                            [solve_parameters(data['width'],parameters,self.parameters)]
                    portdata = PortData(name,width,direction)
                    portdatalist.append({"data":portdata,"default":data.get('default')})
                else:
                    # get interface 
                    thisintf = tlifilehandler[data['type']]
                    if thisintf is None:
                        raise IndexError(f"attempted to use interface {data['type']}, but it was not loaded, did you forget a 'requires'?")
                    thisintf = thisintf[0]
                    thisintf_portdata = thisintf.to_portdata(data['direction'],data.get('parameters',{}),prefix=name)
                    portdatalist.extend(thisintf_portdata)

            return portdatalist
        else:
            # get the port data from the file and solve the parameters for each port
            vlogports = self.vlogfile_ports
            portsdata = []
            for port in vlogports:

                # solve parameters:
                width = [solve_parameters(x,parameters,self.parameters) for x in port.width]\
                    if isinstance(port.width,list) else \
                        [solve_parameters(port.width,parameters,self.parameters)]
                
                # as PortData is immutable, we will create a new object width the solved parameters and append it to the list.
                portsdata.append({"data":PortData(port.net_name,width,port.direction),"default":None})
                

            return portsdata


    def to_verilog(self) -> str:
        # create a new verilog module
        ports = self.to_portdata(self.parameters)
        
        vlogmod = VerilogModule(self.name,self.parameters,ports)

        return vlogmod.build()
        
    

    def to_instance(self,instance_name,netlist:dict,parameter_assignment:dict={}) -> str:
         # create a new verilog module
        ports = self.to_portdata(self.parameters)
    
        vlogmod = VerilogModule(self.name,self.parameters,ports)       

        return vlogmod.build_instance(instance_name,parameter_assignment,netlist)
        
    def get_name_of_intf_port(self,basename,portname) -> str:

        if self.file_path['path'] == "":
            return[f"{basename}_{portname}"]


        if portname in self.ports[basename].get('override',{}):
            return [self.ports[basename]['override'][portname]]


        regex_str = fr"({basename}[a-zA-Z0-9_]*{portname}$)|({portname}[a-zA-Z0-9_]*{basename})"
        ports_found = find_port(self.vlogfile_ports,basename,regex_str)

        return ports_found


    def compare_block2vlog(self,rev:str) -> bool:
        if self.file_path['path'] == "":
            # this is a blackbox, nothing to compare to.
            return True
        tlifilehandler = TliFileHandler()
        expanded = expandvars(self.file_path['path'])

        # get the rev path and solve it as well
        if rev != "":
            expanded_rev = expandvars(self.revs[rev]['path'])
            expanded = f"{expanded_rev}/{expanded}"
        elif not isabs(expanded):
            raise ValueError(f"file {self.path} has no revs and the verilog path its refferning to is not absolute.")
        
        self.vlogfile = VlogTreeTools(expanded)
        self.vlogfile_ports = self.vlogfile.get_ports(self.name)

        portnames = [x.net_name for x in self.vlogfile_ports]
        # TODO: validate widths...?
        # for each port, clock and reset, we need to walk the verilog ports and ensure it's correct.
        for toml_port_name,toml_port_data in self.ports.items():
            # port handling
            if toml_port_data['type'] in ["port","clock","reset"]:
                ports_found = find_port(self.vlogfile_ports,toml_port_name,None)

                if not ports_found:
                    raise ValueError(f"Toml port {toml_port_name}, does not exist in file {expanded}")
                elif len(ports_found) > 1:
                    log.warning(f"found more than one matching port for {toml_port_name} in file {expanded}")
                thisportdata = next(filter(lambda x:ports_found[0]==x.net_name,self.vlogfile_ports))

                portnames.remove(thisportdata.net_name)                

                if toml_port_data['direction'] != str(thisportdata.direction):
                    raise ValueError(f"Toml port {toml_port_name} has a different direction than in file {expanded}")

            # interface handling
            else:
                # get interface 
                thisintf = tlifilehandler[toml_port_data['type']]
                if thisintf is None:
                    raise IndexError(f"attempted to use interface {toml_port_data['type']}, but it was not loaded, did you forget a 'requires'?")
                thisintf = thisintf[0]
                for intf_port in thisintf.ports.keys():
                    regex_str = fr"({toml_port_name}[a-zA-Z0-9_]*{intf_port}$)|({intf_port}[a-zA-Z0-9_]*{toml_port_name})"
                    modportdata = thisintf.modports[toml_port_data['direction']][intf_port]
                    is_optional = modportdata['presence']
                    is_override = intf_port in toml_port_data.get('override',{})

                    if is_override:
                        # ensure that the override port actually exists.
                        assigned_port = toml_port_data['override'][intf_port]
                        ports_found = find_port(self.vlogfile_ports,"",assigned_port)
                    else:
                        ports_found = find_port(self.vlogfile_ports,toml_port_name,regex_str)
                    
                    if not ports_found and (is_optional=="required"):
                        raise ValueError(f"non optional port {intf_port} of interface {thisintf.name} for interface name {toml_port_name}, does not exist in file {expanded}")
                    elif len(ports_found) > 1:
                         log.warning(f"found more than one matching interface port {intf_port} in file {expanded}")

                    if ports_found and not is_override: 
                        thisportdata = next(filter(lambda x:ports_found[0] in x.net_name,self.vlogfile_ports)) 
                        if modportdata['direction'] != str(thisportdata.direction):
                            raise ValueError(f"Toml interface port {intf_port} of interface {toml_port_name} has a different direction than in file {expanded}")
                        portnames.remove(thisportdata.net_name)

        if portnames:
            # get all undefined ports and remove the override ports from them.
            override_values = set(tuple(value.get('override',{}).values())\
                                  for key,value in self.ports.items()\
                                  )
            overrides = set([el for x in override_values for el in x])
            remaining_ports =set([x for x in portnames])

            for x in overrides:
                remaining_ports.discard(x)

            if remaining_ports:
                undefined = "\n".join(remaining_ports)
                raise ValueError(f"the following verilog ports of file {expanded} we're not defined in the toml:\n {undefined}")

        # check that all parameters defined are correct
        vlogparams = self.vlogfile.get_parameters(self.name)
        
        diff = self.parameters.keys() ^ vlogparams.keys()
        if diff:
            raise ValueError(f"unknown or missing verilog parameter: {diff}")
            
        return True